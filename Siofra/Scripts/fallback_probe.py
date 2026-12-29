"""How coarse are the stand-ins that rays see in place of the Nanite meshes of L_AldrethWakes? Changes nothing.

Run with UnrealEditor-Cmd Siofra.uproject -run=pythonscript -script=<this file>; look for FALL in the log.
"""
import unreal as ue

ue.get_editor_subsystem(ue.LevelEditorSubsystem).load_level('/Game/Maps/L_AldrethWakes')
seen = {}
for a in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(ue.StaticMeshComponent):
        if c.static_mesh:
            seen.setdefault(c.static_mesh.get_path_name(), [c.static_mesh, set()])[1].add(a.get_actor_label().split('_x')[0])
for path, (mesh, who) in sorted(seen.items()):
    n = mesh.get_editor_property('nanite_settings')
    if n.get_editor_property('enabled'):
        size = mesh.get_bounding_box()
        drawn = sum(len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, k)[1]) // 3 for k in range(mesh.get_num_sections(0)))
        ue.log('FALL %-44s stand-in %8d triangles, %s, kept %.3f, error %.3f, %4.0f cm wide, used by %s' % (
            path.split('.')[0], drawn, str(n.get_editor_property('fallback_target')).split('.')[-1][:18], n.get_editor_property('fallback_percent_triangles'), n.get_editor_property('fallback_relative_error'), size.max.x - size.min.x, ', '.join(sorted(who))[:80]))
ue.log('FALL done')
