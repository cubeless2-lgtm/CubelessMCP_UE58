import unreal as u
b=u.load_asset('/Game/Blueprints/RetargetedCharacters/ABP_GenericRetarget')
for gn in ['EventGraph','AnimGraph']:
 g=u.BlueprintGraphEditor.get_graph_editor_by_name(b,gn);print(gn,[(n.get_name(),str(n.get_node_title())) for n in g.list_all_nodes()][:24])
print(b.get_editor_property('target_skeleton'))

