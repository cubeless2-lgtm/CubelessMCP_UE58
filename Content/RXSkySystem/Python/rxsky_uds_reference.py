"""Owned UDS-quality comparison baseline; never saves donor assets."""
import json
from pathlib import Path
import unreal
import rxsky_baking as bake

SOURCE='/Game/UltraDynamicSky/'
ROOT=bake.ROOT+'/ReferenceUDS/'

def copy_preserved_volumes():
    """Retarget source-sheet metadata without regenerating authored voxel data."""
    result={}
    for name in ('FormationVolume','3D_Cells_64','3D_Cells_32'):
        source=SOURCE+'Textures/3D_Clouds/'+name
        target=ROOT+'Textures/3D_Clouds/'+name+'_Voxels'
        if unreal.EditorAssetLibrary.does_asset_exist(target):
            raise RuntimeError('Preserved volume already exists: '+target)
        copied=unreal.EditorAssetLibrary.duplicate_asset(source,target)
        sheet=copied.get_editor_property('source2d_texture')
        if sheet:
            own_sheet=unreal.load_asset(sheet.get_path_name().replace(SOURCE,ROOT))
            assert own_sheet
            # VolumeTexture::PostEditChangeProperty rebuilds Source from the 2D
            # sheet. The donor has authored voxels that must survive this remap.
            copied.set_editor_property('source2d_texture',own_sheet,
                notify_mode=unreal.PropertyAccessChangeNotifyMode.NEVER)
        bake.save(copied)
        result[name]=target
    return result

def build():
    bake.require_bake_map()
    registry=unreal.AssetRegistryHelpers.get_asset_registry()
    options=unreal.AssetRegistryDependencyOptions(include_soft_package_references=True,include_hard_package_references=True)
    pending=[SOURCE+'Materials/Material_Instances/Volumetric_Clouds_default',
             SOURCE+'Textures/3D_Clouds/FormationVolume',SOURCE+'Textures/3D_Clouds/3D_Cells_64',
             SOURCE+'Textures/Clouds/CloudsTurbulence']
    seen=set()
    while pending:
        path=pending.pop()
        if path in seen: continue
        seen.add(path)
        pending.extend(str(d) for d in registry.get_dependencies(path,options) if str(d).startswith(SOURCE))
    mapping={p:ROOT+p[len(SOURCE):] for p in seen}
    if any(unreal.EditorAssetLibrary.does_asset_exist(p) for p in mapping.values()):
        raise RuntimeError('Comparison baseline exists; inspect before rebuilding.')
    copies={p:unreal.EditorAssetLibrary.duplicate_asset(p,d) for p,d in mapping.items()}
    assert all(copies.values())
    graphs=json.loads(Path(unreal.Paths.project_saved_dir()+'RXSkyBaking/uds_cloud_reference.json').read_text(encoding='utf-8'))
    for graph in graphs:
        for entry in graph['result']['nodes']:
            old=entry['object_path']
            package=old.split('.')[0]
            new=old.replace(package,mapping[package],1)
            node=unreal.find_object(None,new)
            if not node: raise RuntimeError(new)
            for prop in ('material_function','collection','texture'):
                try: value=node.get_editor_property(prop)
                except Exception: continue
                if value and value.get_path_name().split('.')[0] in copies:
                    node.set_editor_property(prop,copies[value.get_path_name().split('.')[0]])
    for obj in copies.values():
        for prop in ('source2d_texture',):
            try: value=obj.get_editor_property(prop)
            except Exception: continue
            if value and value.get_path_name().split('.')[0] in copies:
                obj.set_editor_property(prop,copies[value.get_path_name().split('.')[0]])
    material=copies[SOURCE+'Materials/Volumetric_Clouds']
    instance=copies[SOURCE+'Materials/Material_Instances/Volumetric_Clouds_default']
    mel=unreal.MaterialEditingLibrary
    mel.set_material_instance_parent(instance,material)
    textures={'Formation Texture':'Textures/3D_Clouds/FormationVolume','3D_Texture':'Textures/3D_Clouds/3D_Cells_64',
              '2D Turbulence':'Textures/Clouds/CloudsTurbulence','Cloud_Profile':'Textures/Volumetric_Clouds/Cloud_Profile'}
    for name,path in textures.items(): mel.set_material_instance_texture_parameter_value(instance,name,copies[SOURCE+path])
    collection=copies[SOURCE+'Materials/Material_Functions/UDS_VolumetricClouds_MPC']
    values=json.loads(Path(unreal.Paths.project_saved_dir()+'RXSkyBaking/uds_live_settings.json').read_text(encoding='utf-8'))['scalars']
    scalars=list(collection.get_editor_property('scalar_parameters'))
    for item in scalars:
        name=str(item.get_editor_property('parameter_name'))
        if name in values: item.set_editor_property('default_value',values[name])
    collection.set_editor_property('scalar_parameters',scalars)
    vectors={'Albedo':(.225,.225,.225,1),'Top Emissive Color':(.042655,.067657,.115516,1.4525),
             'Bottom Emissive Color':(.024171,.038339,.065459,.4525),'3D Noise Scale':(120000,120000,69600,1),
             'Clouds Position':(4510,250,-1255,1)}
    entries=list(collection.get_editor_property('vector_parameters'))
    for item in entries:
        name=str(item.get_editor_property('parameter_name'))
        if name in vectors: item.set_editor_property('default_value',unreal.LinearColor(*vectors[name]))
    collection.set_editor_property('vector_parameters',entries)
    for obj in copies.values(): bake.save(obj)
    mel.recompile_material(material)
    return {'material':material.get_path_name(),'instance':instance.get_path_name(),'packages':len(copies)}

def local_parameters(skip_main=False):
    """Replace collection reads with native local parameters in owned graphs."""
    graphs=json.loads(Path(unreal.Paths.project_saved_dir()+'RXSkyBaking/uds_cloud_reference.json').read_text(encoding='utf-8'))
    collection=unreal.load_asset(ROOT+'Materials/Material_Functions/UDS_VolumetricClouds_MPC')
    values={str(s.get_editor_property('parameter_name')):s.get_editor_property('default_value')
            for kind in ('scalar_parameters','vector_parameters') for s in collection.get_editor_property(kind)}
    values['Cloud Coverage Target Opacity']=0.0
    mel=unreal.MaterialEditingLibrary
    for graph in graphs:
        data=graph['result']
        if skip_main and data.get('graph_type')=='material': continue
        asset=unreal.load_asset(data['material'].replace(SOURCE,ROOT))
        replacements={}
        for node in data['nodes']:
            if node['class']!='MaterialExpressionCollectionParameter': continue
            old=unreal.find_object(None,node['object_path'].replace(SOURCE,ROOT))
            name=str(old.get_editor_property('parameter_name'))
            value=values[name]
            cls=unreal.MaterialExpressionVectorParameter if isinstance(value,unreal.LinearColor) else unreal.MaterialExpressionScalarParameter
            if isinstance(asset,unreal.MaterialFunction):
                new=mel.create_material_expression_in_function(asset,cls,node['x']-200,node['y'])
            else:
                new=mel.create_material_expression(asset,cls,node['x']-200,node['y'])
            new.set_editor_property('parameter_name',name)
            new.set_editor_property('default_value',value)
            new.set_editor_property('group','Independent Cloud Settings')
            replacements[node['object_path']]=new
        for node in data['nodes']:
            target=unreal.find_object(None,node['object_path'].replace(SOURCE,ROOT))
            for pin in node.get('inputs',[]):
                source=replacements.get(pin.get('connected_object_path'))
                if source:
                    assert mel.connect_material_expressions(source,'',target,pin['name']), (node['name'],pin['name'])
        for prop in data.get('material_properties',[]):
            source=replacements.get(prop.get('object_path'))
            if source:
                enum={'MP_AmbientOcclusion':unreal.MaterialProperty.MP_AMBIENT_OCCLUSION}[prop['property']]
                assert mel.connect_material_property(source,'',enum)
        if isinstance(asset,unreal.MaterialFunction): mel.update_material_function(asset)
        else: mel.recompile_material(asset)
        bake.save(asset)

def repair_vector_channels(graphs):
    """Preserve collection float4 when reading a vector parameter's RGB/A pins."""
    mel=unreal.MaterialEditingLibrary
    for graph in reversed(graphs):
        data=graph['result']
        asset=unreal.load_asset(data['material'])
        replacements={}
        for entry in data['nodes']:
            if entry['class']!='MaterialExpressionVectorParameter': continue
            source=unreal.find_object(None,entry['object_path'])
            if isinstance(asset,unreal.MaterialFunction):
                joined=mel.create_material_expression_in_function(asset,unreal.MaterialExpressionAppendVector,entry['x']+180,entry['y'])
            else:
                joined=mel.create_material_expression(asset,unreal.MaterialExpressionAppendVector,entry['x']+180,entry['y'])
            assert mel.connect_material_expressions(source,'',joined,'A')
            assert mel.connect_material_expressions(source,'A',joined,'B')
            replacements[entry['object_path']]=joined
        for entry in data['nodes']:
            target=unreal.find_object(None,entry['object_path'])
            for pin in entry.get('inputs',[]):
                joined=replacements.get(pin.get('connected_object_path'))
                if joined and pin.get('connected_output_index')==0:
                    assert mel.connect_material_expressions(joined,'',target,pin['name'])
        if isinstance(asset,unreal.MaterialFunction): mel.update_material_function(asset)
        else: mel.recompile_material(asset)
        bake.save(asset)
