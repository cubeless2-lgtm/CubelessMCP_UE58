import unreal as u,json,math
from pathlib import Path
p=Path(__file__).parent;D='/Game/Study/RailHouse/Dining';fmesh=u.load_asset('/Game/Characters/ST_Characters_JC/Models/Manny/SKM_StylizedFemale');rt=u.load_asset('/Game/Characters/UE5_Mannequins/Rigs/RTG_UEFN_to_UE5_Mannequin');b=u.load_asset(D+'/BP_DiningWalker');A=u.EditorAssetLibrary;L=u.BlueprintEditorLibrary;sub=u.get_engine_subsystem(u.SubobjectDataSubsystem);lib=u.SubobjectDataBlueprintFunctionLibrary
src=(p/'graph06.py').read_text(encoding='utf-8-sig');exec(src[:src.index('for n in list(g.list_all_nodes())')]+src[src.index('def pos('):src.index("names=['ChooseRoute'")]);exec((p/'gaitdsl.py').read_text(encoding='utf-8-sig'))
walker=bp;wc=walker.generated_class().get_path_name();ab=u.load_asset(D+'/ABP_DiningFemale')
g=u.BlueprintGraphEditor.get_graph_editor_by_name(ab,'AnimGraph');ns=g.list_all_nodes();g.remove_nodes([n for n in ns if 'GraphNode_Root' not in n.get_name() and 'RetargetPoseFromMesh' not in n.get_name()]);root=next(n for n in ns if 'GraphNode_Root' in n.get_name()) if False else next(n for n in g.list_all_nodes() if 'GraphNode_Root' in n.get_name());ret=next(n for n in g.list_all_nodes() if 'RetargetPoseFromMesh' in n.get_name());link(ret,'Pose',root,'Result')
s=(p/'femaleik.py').read_text(encoding='utf-8-sig');exec(s[s.index("g=u.BlueprintGraphEditor.get_graph_editor_by_name(ab,'AnimGraph')"):].replace("pr=loc.find_output_pin('Pose')","pr=loc.find_output_pin('ComponentPose')").replace("out.find_output_pin('Pose')","out.list_output_pins()[0]"))

