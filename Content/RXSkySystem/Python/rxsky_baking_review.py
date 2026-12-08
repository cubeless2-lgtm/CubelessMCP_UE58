"""Native, fixed-exposure review setup in the volume baking level."""
import unreal
import rxsky_baking as bake
from rxsky_regions import _custom

TAG='RXSkyBakingReviewOnly'
SKY=bake.ROOT+'/Materials/M_RXSkyBaking_ReviewSky'


def high_quality():
    """Session-only inspection quality; does not change project config."""
    interactive_quality()
    for command in ('r.VolumetricRenderTarget.Mode 3',
                    'r.VolumetricCloud.ViewRaySampleMaxCount 768',
                    'r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 128',
                    'r.VolumetricCloud.ReflectionRaySampleMaxCount 256',
                    'r.VolumetricCloud.Shadow.ReflectionRaySampleMaxCount 96'):
        unreal.SystemLibrary.execute_console_command(bake.world(),command)


def interactive_quality():
    """Thin-layer cloud review; requires a realtime viewport for temporal AA."""
    bake.require_bake_map()
    # The cap alone does not raise samples in a thin layer: UE scales the
    # component's sample budget by ray length / DistanceToSampleMaxCount.
    for command in ('r.AntiAliasingMethod 2', 'r.TemporalAA.Quality 2',
                    'r.VolumetricRenderTarget.Mode 1',
                    'r.VolumetricCloud.SampleMinCount 24',
                    'r.VolumetricCloud.DistanceToSampleMaxCount 5',
                    'r.VolumetricCloud.ViewRaySampleMaxCount 384',
                    'r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 64'):
        unreal.SystemLibrary.execute_console_command(bake.world(),command)


def setup():
    bake.require_bake_map()
    active=bake.cloud_actor().get_component_by_class(unreal.VolumetricCloudComponent).get_editor_property('material')
    if active and active.get_name()=='MI_RXSkyBaking_NativeBaseline':
        # This saved scene owns its native atmosphere, lights and manual exposure.
        # The older sculpted-cloud setup below uses a different radiance scale.
        interactive_quality()
        return SKY
    es=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    mat=unreal.load_asset(SKY) if unreal.EditorAssetLibrary.does_asset_exist(SKY) else None
    if not mat:
        mat=bake.asset(SKY,unreal.Material,unreal.MaterialFactoryNew)
        mat.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property('two_sided',True)
        mat.set_editor_property('is_sky',True)
        position=bake.expression(mat,unreal.MaterialExpressionWorldPosition,-500,0)
        node=_custom(mat,'Review-only sky radiance at fixed exposure',
            'float z=saturate(normalize(Position-float3(30144.592,-12614.359,53806.682)).z); return lerp(float3(.37,.56,.8),float3(.06,.23,.58),sqrt(z))*2600;',
            {'Position':position},unreal.CustomMaterialOutputType.CMOT_FLOAT3,-200,0)
        unreal.MaterialEditingLibrary.connect_material_property(node,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        unreal.MaterialEditingLibrary.recompile_material(mat)
    existing={a.get_actor_label():a for a in bake.actors()}
    sky=existing.get('RXSkyBaking_ReviewSky')
    if not sky:
        sky=es.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(30144.592,-12614.359,53806.682))
        sky.set_actor_label('RXSkyBaking_ReviewSky')
        sky.set_editor_property('tags',[TAG])
    mesh=sky.get_component_by_class(unreal.StaticMeshComponent)
    mesh.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Sphere'))
    mesh.set_material(0,mat)
    mesh.set_cast_shadow(False)
    mesh.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    sky.set_actor_scale3d(unreal.Vector(200000,200000,200000))
    pp=existing.get('RXSkyBaking_ReviewExposure')
    if not pp:
        pp=es.spawn_actor_from_class(unreal.PostProcessVolume,unreal.Vector())
        pp.set_actor_label('RXSkyBaking_ReviewExposure')
        pp.set_editor_property('tags',[TAG])
    pp.set_editor_property('unbound',True)
    pp.set_editor_property('priority',100)
    settings=pp.get_editor_property('settings')
    settings.set_editor_property('override_auto_exposure_method',True)
    settings.set_editor_property('auto_exposure_method',unreal.AutoExposureMethod.AEM_MANUAL)
    settings.set_editor_property('override_auto_exposure_bias',True)
    settings.set_editor_property('auto_exposure_bias',-12)
    settings.set_editor_property('override_auto_exposure_apply_physical_camera_exposure',True)
    settings.set_editor_property('auto_exposure_apply_physical_camera_exposure',False)
    pp.set_editor_property('settings',settings)
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
        unreal.Vector(30144.592,-12614.359,53806.682),unreal.Rotator(pitch=27,yaw=0,roll=0))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    return SKY
