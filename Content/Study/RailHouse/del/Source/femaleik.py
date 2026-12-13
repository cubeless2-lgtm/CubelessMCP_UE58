import unreal as u,json,math
from pathlib import Path
p=Path(__file__).parent;D='/Game/Study/RailHouse/Dining';fmesh=u.load_asset('/Game/Characters/ST_Characters_JC/Models/Manny/SKM_StylizedFemale');rt=u.load_asset('/Game/Characters/UE5_Mannequins/Rigs/RTG_UEFN_to_UE5_Mannequin');b=u.load_asset(D+'/BP_DiningWalker');A=u.EditorAssetLibrary;L=u.BlueprintEditorLibrary;sub=u.get_engine_subsystem(u.SubobjectDataSubsystem);lib=u.SubobjectDataBlueprintFunctionLibrary
src=(p/'graph06.py').read_text(encoding='utf-8-sig');exec(src[:src.index('for n in list(g.list_all_nodes())')]+src[src.index('def pos('):src.index("names=['ChooseRoute'")]);exec((p/'gaitdsl.py').read_text(encoding='utf-8-sig'))
walker=bp;wc=walker.generated_class().get_path_name();ab=u.load_asset(D+'/ABP_DiningFemale')
H=u.BlueprintEditorLibrary;vec=H.get_struct_type(u.load_object(None,'/Script/CoreUObject.Vector'))
for side in ['FootL','FootR','Grip']:
 for key,ty in [('Goal'+side,vec),('Weight'+side,H.get_basic_type_by_name('real'))]:assert H.add_member_variable(ab,key,ty)
for key,ty in [('Walker',H.get_object_reference_type(walker.generated_class())),('Driver',H.get_object_reference_type(u.SkeletalMeshComponent)),('DoorMesh',H.get_object_reference_type(u.SkeletalMeshComponent)),('GripLocal',vec)]:assert H.add_member_variable(ab,key,ty)
L.compile_blueprint(ab)
g=u.BlueprintGraphEditor.get_graph_editor_by_name(ab,'AnimGraph');root=next(n for n in g.list_all_nodes() if 'GraphNode_Root' in n.get_name());ip=root.find_input_pin('Result');pr=ip.list_connected_pins()[0];pr.break_single_pin_link(ip)
def make(menu,x):
 n=g.create_node_from_name(menu,u.Vector2D(x,0),[]);assert n;return n
loc=make('애니메이션|스페이스변환|로컬을컴포넌트로',0);assert pr.try_create_connection(loc.find_input_pin('LocalPose'));pr=loc.find_output_pin('Pose')
for i,(key,bone,pole) in enumerate([('FootL','foot_l','calf_l'),('FootR','foot_r','calf_r'),('Grip','hand_r','lowerarm_r')]):
 x=370*(i+1);n=make('Animation|SkeletalControls|2본IK',x);a=n.get_editor_property('node');a.import_text('(IKBone=(BoneName="'+bone+'"),EffectorLocationSpace=BCS_WorldSpace,JointTargetLocationSpace=BCS_BoneSpace,JointTarget=(BoneReference=(BoneName="'+pole+'")),JointTargetLocation=(X=0,Y=0,Z=0))');n.set_editor_property('node',a)
 for pin,k,dy in [('EffectorLocation','Goal'+key,260),('Alpha','Weight'+key,350)]:
  ins(n,pin,var(k,x-90,dy))
 assert pr.try_create_connection(n.find_input_pin('ComponentPose'));pr=n.find_output_pin('Pose')
out=make('애니메이션|스페이스변환|컴포넌트에서로컬로',1530);assert pr.try_create_connection(out.find_input_pin('ComponentPose'));assert out.find_output_pin('Pose').try_create_connection(ip);root.set_node_pos(u.IntPoint(1830,0));L.compile_blueprint(ab);assert ab.get_editor_property('status')==u.BlueprintStatus.BS_UP_TO_DATE;assert A.save_loaded_asset(ab,False)

