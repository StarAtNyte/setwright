"""Find where a photograph was taken from, and coloured 3D points of what it shows, with MapAnything.

python camera.py PHOTO OUT_DIR MODEL_DIR

MODEL_DIR holds config.json and model.safetensors of facebook/map-anything-apache (setup.sh). Writes OUT_DIR/cameras.json
(OpenCV camera-to-world, world Z up, predicted metres, not calibrated) and OUT_DIR/reference_samples.npz (vertices, colors,
pixel_yx). Uses the graphics card when one is visible, else the processor.

The alignment with the floor and the files it writes are taken from AHA-3D (tools/pi3x/reconstruct.py and geometry.py),
Copyright 2026 Congrong Xu, Apache License 2.0 (licenses/AHA-3D-LICENSE.txt). Changed: MapAnything instead of Pi3X, one
photograph only, no video, no run reports, also runs without a graphics card.
"""
import json
import os
import sys

import numpy as np
import torch
from PIL import Image
from mapanything.models import MapAnything

photo, out, model_dir = sys.argv[1:4]
SIDE, MAX_POINTS = 518, 350000  # the longest side MapAnything was trained on; the lens is worse at larger sizes


def stats(a):
    a=np.asarray(a); a=a[np.isfinite(a)]
    return {'count':int(a.size),'median':float(np.median(a)),'p90':float(np.percentile(a,90))} if a.size else {'count':0}

def world_alignment(points,valid,cameras):
    up=-cameras[:,:3,1].mean(0);up/=np.linalg.norm(up)
    normals=np.cross(points[:,1:-1,2:]-points[:,1:-1,:-2],points[:,2:,1:-1]-points[:,:-2,1:-1])
    norms=np.linalg.norm(normals,axis=-1)
    horizontal=(np.abs(normals@up)/np.maximum(norms,1e-12)>0.9)&valid[:,1:-1,1:-1]
    candidate=points[:,1:-1,1:-1][horizontal]
    rng=np.random.default_rng(42)
    if len(candidate)>20000:candidate=candidate[rng.choice(len(candidate),20000,replace=False)]
    camera_height=np.median(cameras[:,:3,3]@up)
    candidate=candidate[candidate@up<camera_height-0.5]
    info={'status':'camera-up only; no floor accepted','floor_plane_is_measured_ground_truth':False}
    origin=cameras[0,:3,3].copy()
    if len(candidate)>100:
        heights=candidate@up
        lo,hi=np.percentile(heights,[2,98]);edges=np.arange(lo,hi+0.05,0.05)
        if len(edges)>3:
            counts,_=np.histogram(heights,edges)
            # Choose the lowest substantial height mode; a floor hypothesis, not semantics.
            peaks=[i for i in range(1,len(counts)-1) if counts[i]>=max(50,0.2*counts.max()) and counts[i]>=counts[i-1] and counts[i]>=counts[i+1]]
            if peaks:
                floor_h=(edges[peaks[0]]+edges[peaks[0]+1])/2
                low=candidate[np.abs(heights-floor_h)<0.12]
                best=None;best_count=0
                for _ in range(180):
                    a,b,c=low[rng.choice(len(low),3,replace=False)]
                    n=np.cross(b-a,c-a);length=np.linalg.norm(n)
                    if length<1e-8:continue
                    n/=length
                    if n@up<0:n=-n
                    if n@up<0.94:continue
                    d=-n@a;inside=np.abs(low@n+d)<0.025
                    if inside.sum()>best_count:best=(n,d,inside);best_count=int(inside.sum())
                if best is not None and best_count>=100:
                    fit=low[best[2]];center=fit.mean(0)
                    _,_,v=np.linalg.svd(fit-center,full_matrices=False)
                    n=v[-1];n=n if n@up>0 else -n;d=-n@center
                    origin=cameras[0,:3,3]-(n@cameras[0,:3,3]+d)*n
                    up=n
                    info={'status':'automatic floor hypothesis; visual confirmation required',
                          'plane_normal_raw':n.tolist(),'plane_offset_raw':float(d),
                          'sampled_inliers':best_count,'plane_residual_predicted_m':stats(np.abs(fit@n+d)),
                          'camera_height_predicted_m':stats(cameras[:,:3,3]@n+d),
                          'floor_plane_is_measured_ground_truth':False}
    right=cameras[0,:3,0].copy();right-=up*(right@up);right/=np.linalg.norm(right)
    forward=np.cross(up,right)
    basis=np.stack([right,forward,up])
    transform=np.eye(4);transform[:3,:3]=basis;transform[:3,3]=-basis@origin
    info['world_transform_raw_to_aligned']=transform.tolist()
    return transform,info


image = Image.open(photo).convert('RGB')
ow, oh = image.size
width, height = (round(v * SIDE / max(ow, oh) / 14) * 14 for v in (ow, oh))
rgb = np.asarray(image.resize((width, height), Image.Resampling.LANCZOS))[None]

device = 'cuda' if torch.cuda.is_available() else 'cpu'
torch.hub.set_dir(os.path.join(model_dir, 'hub'))  # the code of its image encoder, fetched once
model = MapAnything.from_pretrained(model_dir).to(device).eval()
mean, std = (torch.tensor(v).view(1, 3, 1, 1) for v in ((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)))
pixels = torch.from_numpy(rgb.copy()).permute(0, 3, 1, 2).float().div_(255)
view = {'img': ((pixels - mean) / std).to(device), 'data_norm_type': ['dinov2']}
pred = model.infer([view], use_amp=device == 'cuda', amp_dtype='bf16', apply_mask=True, mask_edges=True)[0]
points, poses, k = (pred[n].float().cpu().numpy() for n in ('pts3d', 'camera_poses', 'intrinsics'))
valid = pred['mask'][..., 0].cpu().numpy().astype(bool) & np.isfinite(points).all(-1)
if valid.sum() < 100:
    raise SystemExit('too few reliable points in this picture')

transform, floor = world_alignment(points, valid, poses)
pose = (transform @ poses)[0]
picked = np.flatnonzero(valid)
if len(picked) > MAX_POINTS:
    picked = np.random.default_rng(42).choice(picked, MAX_POINTS, replace=False)
frame, y, x = np.unravel_index(picked, valid.shape)
os.makedirs(out, exist_ok=True)
np.savez(os.path.join(out, 'reference_samples.npz'), vertices=points[frame, y, x] @ transform[:3, :3].T + transform[:3, 3],
         colors=rgb[frame, y, x], pixel_yx=np.column_stack((y, x)))
with open(os.path.join(out, 'cameras.json'), 'w') as f:  # last: setwright.sh takes it as the sign that this step is done
    json.dump({'convention': 'camera-to-world OpenCV camera axes (right, down, forward); aligned world Z up', 'units': 'predicted metres; uncalibrated',
               'floor_alignment': floor, 'original_size_wh': [ow, oh], 'processed_size_wh': [width, height],
               'frames': [{'c2w': pose.tolist(), 'intrinsics': k[0].tolist()}]}, f, indent=2)
print('camera found on', device)
