"""Match the owned RX preview to the NativeBaseline atmospheric environment.

Editor authoring only. Saved actors/materials use native engine classes, and
the existing RX Blueprint continues to drive the sun through its TOD controls.
"""
import unreal
import rxsky_baking as bake

SKY_LABEL = "RXSkyBaking_NativeAtmosphere"
FOG_LABEL = "RXSkyBaking_NativeHorizonFog"
EXPOSURE_LABEL = "RXSkyBaking_NativeExposure"


def _preview():
    if bake.world().get_path_name().split(".")[0] != bake.PREVIEW_MAP:
        raise RuntimeError("Open the dedicated L_RXSkyBaking_Preview level")
    matches = [a for a in bake.actors() if a.get_class().get_path_name().startswith(
        bake.ROOT + "/Blueprints/BP_RXSkyBaking_Preview.")]
    if len(matches) != 1:
        raise RuntimeError("Exactly one owned RX preview actor is required")
    return matches[0]


def _component(actor, name):
    return next(c for c in actor.get_components_by_class(unreal.ActorComponent) if c.get_name() == name)


def _native_actor(label, cls):
    existing = [a for a in bake.actors() if a.get_actor_label() == label]
    if existing:
        if len(existing) != 1 or not isinstance(existing[0], cls):
            raise RuntimeError("Unexpected existing actor: " + label)
        return existing[0]
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(cls, unreal.Vector(0, 0, 0))
    actor.set_actor_label(label)
    return actor


def apply(set_reference_time=False, set_review_camera=False):
    """Apply the captured reference environment; original project assets are read-only."""
    actor = _preview()
    scalar_settings = {
        "SunIntensity": 20.0, "SkyIntensity": .15, "EnableGodRays": False,
        "SunVolumeStrength": 1.0, "HighSunVolumeScale": 1.0,
        "CloudHaze": 0.0, "CloudSkyBlend": 0.0, "CloudSkyEdgeBlend": 0.0,
        "DayMidtoneSkyBlend": 0.0, "SilverLiningStrength": 0.0,
        "MultipleScatteringStrength": 0.0, "DetailContrast": 1.0,
    }
    if set_reference_time:
        # Existing RX orbit: sunrise 06:00, noon 12:00. Photon direction in
        # NativeBaseline is pitch=-35/yaw=65, hence the sun azimuth is 245.
        scalar_settings.update(TimeOfDay=6.0 + 35.0/15.0, SunAzimuth=245.0, TOD=False)
    for name, value in scalar_settings.items():
        actor.set_editor_property(name, value)
    for phase in ("Dawn", "Day", "Sunset", "Twilight", "Night"):
        # SkyAtmosphere supplies solar reddening; an additional palette here
        # would tint the light twice. SkyLight recaptures that physical sky.
        actor.set_editor_property(phase + "DirectColor", unreal.LinearColor(1, 1, 1, 1))
        actor.set_editor_property(phase + "AmbientColor", unreal.LinearColor(1, 1, 1, 1))
        if phase != "Night":
            actor.set_editor_property(phase + "SunLevel", 1.0)
    actor.call_method("UpdateSky")

    sky_actor = _native_actor(SKY_LABEL, unreal.SkyAtmosphere)
    sky = sky_actor.get_component_by_class(unreal.SkyAtmosphereComponent)
    sky_properties = {
        "bottom_radius": 6360.0, "atmosphere_height": 60.0,
        "ground_albedo": unreal.Color(170, 170, 170, 255),
        "rayleigh_scattering_scale": .0331000015,
        "rayleigh_scattering": unreal.LinearColor(.1752869934, .4096072316, 1, 30.211479187),
        "rayleigh_exponential_distribution": 8.0,
        "mie_scattering_scale": .00399600016,
        "mie_scattering": unreal.LinearColor(1, 1, 1, 1),
        "mie_absorption_scale": .000444000005,
        "mie_absorption": unreal.LinearColor(1, 1, 1, 1),
        "mie_anisotropy": .8, "mie_exponential_distribution": 1.2,
        "aerial_pespective_view_distance_scale": 1.0, "height_fog_contribution": 1.0,
        "sky_luminance_factor": unreal.LinearColor(.55, .55, .55, 1),
    }
    for name, value in sky_properties.items():
        sky.set_editor_property(name, value)
    fog_actor = _native_actor(FOG_LABEL, unreal.ExponentialHeightFog)
    fog = fog_actor.get_component_by_class(unreal.ExponentialHeightFogComponent)
    for name, value in {
        "fog_density": .003, "fog_height_falloff": .1, "start_distance": 100000.0,
        "fog_max_opacity": 1.0, "enable_volumetric_fog": False,
        "fog_inscattering_luminance": unreal.LinearColor(0, 0, 0, 1),
        "directional_inscattering_luminance": unreal.LinearColor(0, 0, 0, 1),
    }.items():
        fog.set_editor_property(name, value)
    _component(actor, "SkyDome").set_visibility(False)
    _component(actor, "HeightFog").set_visibility(False)
    sun = _component(actor, "SunLight")
    sun.set_editor_property("atmosphere_sun_light", True)
    sun.set_editor_property("atmosphere_sun_light_index", 0)
    sun.set_editor_property("cloud_shadow_on_atmosphere_strength", 0.0)
    sun.set_editor_property("forward_shading_priority", 1)
    _component(actor, "MoonLight").set_editor_property("forward_shading_priority", 0)
    fill = _component(actor, "SkyFill")
    fill.set_editor_property("real_time_capture", True)
    fill.set_editor_property("volumetric_scattering_intensity", 1.0)
    pp = _native_actor(EXPOSURE_LABEL, unreal.PostProcessVolume)
    pp.set_editor_property("unbound", True)
    pp.set_editor_property("priority", 100.0)
    settings = pp.get_editor_property("settings")
    for name, value in {
        "override_auto_exposure_method": True, "auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL,
        "override_auto_exposure_bias": True, "auto_exposure_bias": .6,
        "override_auto_exposure_apply_physical_camera_exposure": True,
        "auto_exposure_apply_physical_camera_exposure": False,
    }.items():
        settings.set_editor_property(name, value)
    pp.set_editor_property("settings", settings)
    # The physical sky and approximate cloud aerial position use the same
    # observer height as the captured volume reference (100 m).
    if set_review_camera:
        unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
            unreal.Vector(0, 0, 10000), unreal.Rotator(pitch=25.4, yaw=112.4, roll=0))
    return verify()


def apply_tod():
    """Configure native lighting and editable five-phase cloud ambience."""
    import rxsky_tod_material as material
    actor = _preview()
    apply()
    instance = unreal.load_asset(bake.ROOT + "/Materials/MI_RXSkyBaking_PreviewClouds")
    # Environment adjustments must preserve the chosen single-texture format.
    static_parent = bake.ROOT + "/Materials/M_RXSkyBaking_StaticClouds"
    if instance.get_editor_property("parent").get_path_name().split('.')[0] != static_parent:
        material.update()
        unreal.MaterialEditingLibrary.set_material_instance_parent(instance, unreal.load_asset(material.TARGET))
    for name, value in {
        "NativeTransportScale": 2.2, "NativeAmbientScale": 4.5,
        "NativeCloudAltitudeKm": .85, "ForwardAnisotropy": .85,
    }.items():
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(instance, name, value)
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(instance,
        "NativeAmbientColor", unreal.LinearColor(.045, .049, .065459, 1))
    # AmbientColor and CloudAmbientLevel are existing exposed RX TOD controls.
    # Direct solar colour comes from SkyAtmosphere, avoiding a second sunset tint.
    phases = {
        "Dawn": (.12, (.62, .70, 1.0)),
        "Day": (.80, (1.0, 1.0, 1.0)),
        "Sunset": (.18, (.80, .65, .80)),
        "Twilight": (.08, (.62, .70, 1.0)),
        "Night": (.06, (.80, .88, 1.0)),
    }
    for phase, (strength, color) in phases.items():
        actor.set_editor_property(phase + "CloudAmbientLevel", strength)
        actor.set_editor_property(phase + "AmbientColor", unreal.LinearColor(*color, 1))
    actor.set_editor_property("ForwardAnisotropy", .85)
    actor.call_method("UpdateSky")
    return verify()


def persist_component_defaults():
    """Keep the owned preview's component visibility stable after reconstruction."""
    _preview()
    path = bake.ROOT + "/Blueprints/BP_RXSkyBaking_Preview"
    bp = unreal.load_asset(path)
    settings = {
        "SkyDome": {"visible": False},
        "HeightFog": {"visible": False},
        "SunLight": {"forward_shading_priority": 1},
        "MoonLight": {"forward_shading_priority": 0},
    }
    templates = {}
    for name in settings:
        template = unreal.find_object(None, path + ".BP_RXSkyBaking_Preview_C:" + name + "_GEN_VARIABLE")
        if not isinstance(template, unreal.SceneComponent):
            raise RuntimeError("Missing owned component template: " + name)
        templates[name] = template
    for name, properties in settings.items():
        for key, value in properties.items():
            templates[name].set_editor_property(key, value)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    _preview().call_method("UpdateSky")
    return verify()


def verify():
    actor = _preview()
    sun = _component(actor, "SunLight")
    fill = _component(actor, "SkyFill")
    pp = next(a for a in bake.actors() if a.get_actor_label() == EXPOSURE_LABEL).get_editor_property("settings")
    return {
        "time": actor.get_editor_property("TimeOfDay"),
        "azimuth": actor.get_editor_property("SunAzimuth"),
        "sun_lux": sun.get_editor_property("intensity"),
        "sun_rotation": str(sun.get_world_rotation()), "sun_color": str(sun.get_light_color()),
        "sky_intensity": fill.get_editor_property("intensity"),
        "manual_exposure_bias": pp.get_editor_property("auto_exposure_bias"),
        "rx_palette_dome_visible": _component(actor, "SkyDome").get_editor_property("visible"),
        "rx_palette_fog_visible": _component(actor, "HeightFog").get_editor_property("visible"),
        "native_atmospheres": sum(a.get_actor_label() == SKY_LABEL for a in bake.actors()),
        "native_fogs": sum(a.get_actor_label() == FOG_LABEL for a in bake.actors()),
    }
