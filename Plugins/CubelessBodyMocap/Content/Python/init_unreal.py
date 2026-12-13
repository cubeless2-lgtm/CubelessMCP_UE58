import unreal

if unreal.is_editor() and "-run=" not in unreal.SystemLibrary.get_command_line().lower():
    import cubeless_rgb_mocap
    cubeless_rgb_mocap.register_menu()
