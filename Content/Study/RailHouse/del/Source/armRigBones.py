import unreal as u
from pathlib import Path
paths=['/Game/Characters/ST_Characters_JC/Models/Manny/SKM_StylizedFemale','/Game/Characters/UE5_Mannequins/Meshes/SKM_Quinn','/Game/ST_Characters_JC/Models/SKM_StylizedFemale']
for path in paths:
 m=u.load_asset(path);w=u.SkinWeightModifier();w.set_skeletal_mesh(m);weights={}
 for i in range(w.get_num_vertices()):
  for b,v in w.get_vertex_weights(i).items():weights[str(b)]=weights.get(str(b),0)+v
 print(path,w.get_num_vertices(),len(weights),[(b,round(v)) for b,v in weights.items() if b.endswith('_l') and not any(k in b for k in ('index','middle','pinky','ring','thumb'))])
print([x for x in dir(u.SkeletalMesh) if 'ref' in x or 'pose' in x]);print([x for x in dir(u.AnimPoseEvaluationOptions) if not x.startswith('_')])

