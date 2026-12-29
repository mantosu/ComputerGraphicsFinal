"""Render one still per Shot_* camera to Saved/Screenshots, then close this editor.

Meant for a separate editor started from the command line, not an open working session.
"""
import os

import unreal as ue

SETTLE = 90  # frames for Lumen and TSR to converge after a camera move
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
viewport = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)

maps = os.environ.get('SIOFRA_MAP', '/Game/Maps/L_SiofraBlockout').split(',')  # several maps share one editor start
shots, sky = [], []
state = dict(i=0, wait=0, task=None)


def next_map():
    shots.clear()  # drop references into the old level before it unloads
    sky.clear()
    name = maps.pop(0)
    if not levels.load_level(name):
        raise RuntimeError('level missing: ' + name)
    everyone = actors.get_all_level_actors()
    shots.extend(sorted((a for a in everyone if a.get_actor_label().startswith('Shot_')), key=lambda a: a.get_actor_label()))
    sky.extend(a for a in everyone if isinstance(a, ue.SkyLight))
    state.update(i=0, wait=0, task=None)


def tick(_):
    try:
        if not state['task'] and state['i'] >= len(shots) and maps:
            next_map()
            return
        if state['task']:
            if not state['task'].is_task_done():
                return
            ue.log('SIOFRA shot done ' + shots[state['i']].get_actor_label())
            state.update(i=state['i'] + 1, wait=0, task=None)
        if state['i'] >= len(shots):
            if maps:
                return
            ue.unregister_slate_post_tick_callback(handle)
            ue.log('SIOFRA all shots done')
            ue.SystemLibrary.quit_editor()
            return
        cam = shots[state['i']]
        if state['wait'] == 0:
            bare = cam.get_actor_label().endswith('_Bare')  # the place without what we added on top
            for a in actors.get_all_level_actors():
                folder = str(a.get_folder_path())
                if folder == 'Siofra/Threshold':
                    a.set_is_temporarily_hidden_in_editor(bare)
                elif folder.startswith('Siofra/Act_'):  # Siofra/Act_D2 exists only for the cameras named Shot_D2*
                    a.set_is_temporarily_hidden_in_editor(not cam.get_actor_label().startswith('Shot_' + folder[11:]))
            viewport.set_level_viewport_camera_info(cam.get_actor_location(), cam.get_actor_rotation())
            ue.AutomationLibrary.finish_loading_before_screenshot()
            for a in sky:
                a.light_component.recapture_sky()
        levels.editor_invalidate_viewports()
        state['wait'] += 1
        if state['wait'] > SETTLE:
            state['task'] = ue.AutomationLibrary.take_high_res_screenshot(1600, 900, cam.get_actor_label() + '.png', cam)
    except Exception as e:
        ue.unregister_slate_post_tick_callback(handle)
        ue.log_error('SIOFRA shoot failed: %r' % e)
        ue.SystemLibrary.quit_editor()


handle = ue.register_slate_post_tick_callback(tick)
