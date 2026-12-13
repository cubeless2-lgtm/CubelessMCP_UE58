import unreal as u,json
from pathlib import Path
print(u.SkeletonModifier.get_bone_transform.__doc__)
paths=['/Game/Characters/ST_Characters_JC/Models/Manny/SKM_StylizedFemale','/Game/Characters/UE5_Mannequins/Meshes/SKM_Quinn','/Game/ST_Characters_JC/Models/SKM_StylizedFemale','/Game/Characters/ST_Characters_JC/Models/SKM_StylizedFemale']
out={}
for path in paths:
 m=u.load_asset(path);s=u.SkeletonModifier();s.set_skeletal_mesh(m);data={}
 for b in s.get_all_bone_names():
  t=s.get_bone_transform(b,True);data[str(b)]=[list(t.translation.to_tuple()),list(t.rotation.to_tuple())]
 out[path]=data
Path(__file__).with_name('armRefs.json').write_text(json.dumps(out))

