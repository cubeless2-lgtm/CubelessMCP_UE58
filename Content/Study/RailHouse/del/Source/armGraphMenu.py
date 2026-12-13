import unreal as u
a=u.load_asset('/Game/Characters/UE5_Mannequins/Rigs/ABP_Quinn_PostProcess');g=u.BlueprintGraphEditor.get_graph_editor_by_name(a,'AnimGraph')
print([(n.get_class().get_name(),str(n.get_node_title())) for n in g.list_all_nodes()][:12])
print([str(s) for s in g.list_available_nodes([]) if any(k in str(s).lower() for k in ['채널','입력포즈','입력 포즈','inputpose','input pose','ref pose','레퍼런스포즈','레퍼런스 포즈','reference pose','blendbone'])][:32])
print([s for s in dir(g) if 'node' in s][:80])

