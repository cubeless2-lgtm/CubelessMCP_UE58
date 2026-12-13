import unreal as u
from pathlib import Path
p=Path(__file__).parent;m=u.load_asset('/Game/Characters/ST_Characters_JC/Models/Manny/SKM_StylizedFemale');t=u.AssetExportTask();t.object=m;t.filename=str(p/'ReviewFemaleBind.fbx');t.automated=True;t.prompt=False;t.replace_identical=True;o=u.FbxExportOption();o.level_of_detail=False;o.collision=False;t.options=o;assert u.Exporter.run_asset_export_task(t)
print(m.get_editor_property('asset_import_data').get_first_filename())

