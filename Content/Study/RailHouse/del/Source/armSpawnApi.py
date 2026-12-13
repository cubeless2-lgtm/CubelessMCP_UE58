import unreal as u
for c in [u.World,u.Actor,u.GameplayStatics,u.EditorActorSubsystem,u.EditorLevelLibrary]:print(c.__name__,[k for k in dir(c) if 'spawn' in k or 'component_by_class' in k])
