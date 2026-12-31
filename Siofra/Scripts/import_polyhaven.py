"""Import the downloaded Poly Haven sources into /Game/PolyHaven. Run inside Unreal Editor 5.6.

Assets that already exist are left alone, so re-running is cheap.
"""
import glob
import os

import unreal as ue

SRC = ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()) + 'SourceAssets'
DST = '/Game/PolyHaven'

assets = ue.EditorAssetLibrary
tools = ue.AssetToolsHelpers.get_asset_tools()
meshes = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)


def task(path, folder):
    t = ue.AssetImportTask()
    for k, v in dict(filename=path, destination_path=folder, automated=True, replace_existing=False, save=False,
                     async_=False).items():
        t.set_editor_property(k, v)
    return t


jobs = []
for path in sorted(glob.glob(SRC + '/models/*/*.gltf')):
    name = os.path.splitext(os.path.basename(path))[0]
    folder = '%s/Models/%s' % (DST, name)
    if not assets.does_directory_have_assets(folder, True):
        jobs.append(task(path, folder))
for path in sorted(glob.glob(SRC + '/models/*/textures/*_alpha_2k.jpg') + glob.glob(SRC + '/textures/*/*.jpg')):
    name = os.path.splitext(os.path.basename(path))[0]
    folder = DST + '/Textures'
    if not assets.does_asset_exist(folder + '/' + name):
        jobs.append(task(path, folder))
if jobs:
    tools.import_asset_tasks(jobs)

for path in assets.list_assets(DST, True):
    a = ue.load_asset(path.split('.')[0])
    name = a.get_name()
    if isinstance(a, ue.Texture2D):
        if path.startswith(DST + '/Textures/') and not name.endswith('Diffuse'):
            normal = name.endswith('nor_dx')
            a.set_editor_property('srgb', False)
            a.set_editor_property('compression_settings', ue.TextureCompressionSettings.TC_NORMALMAP if normal
                                  else ue.TextureCompressionSettings.TC_MASKS)
        ue.log('SIOFRA tex %s srgb=%s comp=%s flipG=%s' % (path.split('.')[0], a.get_editor_property('srgb'),
               a.get_editor_property('compression_settings').name, a.get_editor_property('flip_green_channel')))
    elif isinstance(a, ue.StaticMesh):
        leafy = any(k in path for k in ('fern', 'moss_01/', 'grass'))
        if not leafy:
            n = a.get_editor_property('nanite_settings')
            if not n.get_editor_property('enabled'):
                n.set_editor_property('enabled', True)
                meshes.set_nanite_settings(a, n, True)
        b = a.get_bounding_box()
        ue.log('SIOFRA mesh %s min=(%.0f %.0f %.0f) max=(%.0f %.0f %.0f) nanite=%s' % (
            path.split('.')[0], b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, not leafy))
assets.save_directory(DST, only_if_is_dirty=True, recursive=True)
ue.log('SIOFRA import finished, new jobs: %d' % len(jobs))
