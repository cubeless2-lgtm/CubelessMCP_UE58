import json,unreal as u,traceback
from pathlib import Path
p=Path(__file__).parent;ed=u.get_editor_subsystem(u.UnrealEditorSubsystem);lev=u.get_editor_subsystem(u.LevelEditorSubsystem);assert ed.get_game_world() is None
mesh=u.load_asset('/Game/Characters/ST_Characters_JC/Models/Manny/SKM_StylizedFemale');clip=u.load_asset('/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Right');bp=u.load_asset('/Game/Study/RailHouse/Dining/BP_DiningWalker');sm=u.SkeletonModifier();sm.set_skeletal_mesh(mesh);bones=[str(b) for b in sm.get_all_bone_names()];root=None;rows=[];frames=0;idx=0
def sample(m):
 return {b:list(m.get_socket_transform(b,u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE).translation.to_tuple()) for b in bones}
def tick(dt):
 global root,frames,idx
 try:
  w=ed.get_game_world()
  if not w:return
  walker=u.GameplayStatics.get_actor_of_class(w,bp.generated_class())
  if not walker:return
  if root is None:
   t=u.Transform(location=[210,-460,0]);gs=u.get_default_object(u.GameplayStatics);next(c for c in walker.get_components_by_class(u.SkeletalMeshComponent) if c.get_name()=='FemaleBody').set_visibility(False);root=gs.call_method('BeginDeferredActorSpawnFromClass',args=(w,u.SkeletalMeshActor.static_class(),t,u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT));gs.call_method('FinishSpawningActor',args=(root,t,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
   m=root.skeletal_mesh_component;m.set_skinned_asset_and_update(mesh);m.visibility_based_anim_tick_option=u.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES;m.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE);m.play_animation(clip,False);m.set_play_rate(0);m.set_position(26/30,False)
   root.set_actor_location(u.Vector(140,590,0),False,True);root.set_actor_rotation(u.Rotator(0,0,0),False)
  frames+=1;m=root.skeletal_mesh_component
  cam=u.GameplayStatics.get_actor_of_class(w,u.CameraActor)
  mid=root.get_actor_location()+u.Vector(0,0,112)
  eye=mid+u.Vector(100,205,12)
  cam.set_actor_location(eye,False,True);cam.set_actor_rotation(u.MathLibrary.find_look_at_rotation(eye,mid),False)
  if frames in (7,18):
   (p/('armVisualPose'+str(frames)+'.txt')).write_text(str((m.get_position(),m.get_anim_instance(),m.get_anim_instance().get_animation_asset(),m.get_socket_transform('lowerarm_l',u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE),m.get_socket_transform('hand_l',u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE))))
  if frames==1:m.set_editor_property('disable_post_process_blueprint',True)
  if frames in (8,19):
   nm='before' if frames==8 else 'after'
   u.SystemLibrary.execute_console_command(w,'HighResShot 1 filename="'+(p/('FemaleWalk26_'+nm+'.png')).as_posix()+'"')
  if frames==12:m.set_editor_property('disable_post_process_blueprint',False)
  if frames in (2,13):
   m.play_animation(clip,False);m.set_play_rate(0);m.set_position(26/30,False)
  if frames>=24:u.unregister_slate_post_tick_callback(h);lev.editor_request_end_play()
 except Exception:
  (p/'armVisualError.txt').write_text(traceback.format_exc());u.unregister_slate_post_tick_callback(h);lev.editor_request_end_play()
h=u.register_slate_post_tick_callback(tick);lev.editor_request_begin_play()







