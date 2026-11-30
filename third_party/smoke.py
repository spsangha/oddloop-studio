"""Headless Blender 4.2.3 CPU smoke test. Never touches any production scene."""
from array import array
import gzip
import importlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import traceback
import wave
import zipfile

import addon_utils
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
OUT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
REPORT = {"blender": bpy.app.version_string, "engine": "Cycles CPU",
          "scope": "Public assets only. No HumGen retarget or purchased assets.", "items": []}
FLIP_REF = "838988ed13ad46114fec2168d7a94723bdfc4d9a"


def material(name, color, roughness=0.36):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    return mat


def reset():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.context.scene.frame_set(1)


def render(slug, objects, view=(2.1, -3.5, 1.7)):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new("Smoke studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.035, .065, .096, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .55
    scene.view_settings.view_transform = "AgX"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in objects:
        evaluated = obj.evaluated_get(dg)
        points.extend(evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box)
    if not points:
        raise RuntimeError("No renderable bounds")
    low = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center = (low + high) * .5
    span = max((high - low).length, .1)
    direction = Vector(view).normalized()
    location = center + direction * (2.8 * span)
    bpy.ops.object.camera_add(location=location)
    cam = bpy.context.object
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    inv_rot = cam.rotation_euler.to_quaternion().inverted()
    projected = [inv_rot @ (p - center) for p in points]
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.35 * max(max(abs(p.x), abs(p.y)) for p in projected)
    cam.data.clip_end = max(100, 6 * span)
    cam.data.clip_start = max(.0001, span / 2000)
    scene.camera = cam
    for xyz, power, color in [
        ((2, -2, 3), 155, (1.0, .84, .72)),
        ((-3, -1, 1), 85, (.65, .81, 1.0)),
        ((1, 2, 1.5), 140, (.65, .88, 1.0)),
    ]:
        xyz = center + span * .6 * Vector(xyz)
        bpy.ops.object.light_add(type="AREA", location=xyz)
        light = bpy.context.object
        light.rotation_euler = (center - xyz).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = power * span**2
        light.data.color = color
        light.data.shape = "DISK"
        light.data.size = span * .65
    scene.render.filepath = str(OUT / f"{slug}.png")
    bpy.ops.render.render(write_still=True)
    assert Path(scene.render.filepath).stat().st_size > 3000


def meshes():
    return [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and obj.data.vertices]


def curve_segments(name, segments, radius, mat):
    data = bpy.data.curves.new(name, type="CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 1
    for start, end in segments:
        spline = data.splines.new("POLY")
        spline.points.add(1)
        spline.points[0].co = (*start, 1)
        spline.points[1].co = (*end, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    return obj


def body(test_neck):
    folder = ROOT / "bodyparts3d" / "obj"
    ivory = material("Cortical bone", (.79, .65, .43))
    red = material("Vertebral arteries", (.49, .019, .024))
    gums = material("Gingiva", (.37, .055, .055))
    neck = ("FJ3176", "FJ3177", "FJ3161", "FJ3164", "FJ3167", "FJ3170", "FJ3172",
            "FJ1725", "FJ1725M")
    files = neck if test_neck else ("FJ3289", *(f"FJ{i}" for i in range(1252, 1282)))
    for part in files:
        bpy.ops.wm.obj_import(filepath=str(folder / f"{part}.obj"), forward_axis="NEGATIVE_Y",
                              up_axis="Z", global_scale=.01)
        obj = bpy.context.selected_objects[0]
        obj.data.materials.clear()
        obj.data.materials.append(red if part.startswith("FJ1725") else
                                  gums if part in {"FJ1252", "FJ1253"} else ivory)
        for face in obj.data.polygons:
            face.use_smooth = True
        sub = obj.modifiers.new("Smoke subdivision level 1", "SUBSURF")
        sub.levels = sub.render_levels = 1
    return meshes(), {"objects": len(meshes()), "ids": files, "subdivision": 1,
                      "shader": "Principled bone, separate arteries and gums",
                      "source_axis": "Z retained for preview"}


def motion(kind):
    if kind == "HOLD":
        name = "stand_and_reach_1st_depth_left_side_04.bvh"
        source = ROOT / "hold" / "bvh" / (name + ".gz")
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / name
            original = gzip.decompress(source.read_bytes())
            path.write_bytes(original)
            header = original.split(b"MOTION", 1)[1][:120]
            source_fps = 1 / float(re.search(rb"Frame Time:\s*([\d.]+)", header).group(1))
            bpy.ops.import_anim.bvh(filepath=str(path), axis_forward="-Y", axis_up="Z",
                                   global_scale=1, use_fps_scale=False, update_scene_fps=True)
        source_axis = "Z_UP_WORLD_ORIGIN / Z up"
    else:
        from io_scene_fbx import parse_fbx
        archive = next((ROOT / "kinemiq").glob("*FBX.zip"))
        with tempfile.TemporaryDirectory() as work, zipfile.ZipFile(archive) as z:
            path = Path(z.extract("FBX/Action_sit_down.fbx", work))
            fbx, _ = parse_fbx.parse(str(path))
            settings = next(e for e in fbx.elems if e.id == b"GlobalSettings")
            property_table = next(e for e in settings.elems if e.id == b"Properties70")
            axis = {e.props[0]: e.props[-1] for e in property_table.elems if e.id == b"P"}
            source_axis = f"{'+' if axis[b'UpAxisSign'] > 0 else '-'}{'XYZ'[axis[b'UpAxis']]}"
            bpy.context.scene.render.fps = 24
            bpy.ops.import_scene.fbx(filepath=str(path), use_anim=True, use_manual_orientation=False)
        source_fps = None  # Report the scene rate set by the importer; don't assume the source rate.
    arm = next(obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE")
    action = arm.animation_data.action
    assert len(arm.data.bones) > 10 and action
    lo, hi = action.frame_range
    assert hi > lo
    frame = round(lo + (hi - lo) * (.61 if kind == "HOLD" else .85))
    bpy.context.scene.frame_set(frame)
    segments = [(arm.matrix_world @ b.head, arm.matrix_world @ b.tail)
                for b in arm.pose.bones if b.length > 0]
    span = max((end - start).length for start, end in segments)
    proxy = curve_segments("Pose-bone visualization", segments, max(.0001, span * .019),
                           material("Motion skeleton", (.18, .65, .85)))
    for obj in meshes():
        obj.hide_render = True
    return [proxy], {"file": path.name, "bones": len(arm.data.bones),
                     "frames": [lo, hi], "preview_frame": frame,
                     "source_up": source_axis, "blender_up": "+Z",
                     "source_fps": source_fps, "blender_fps": bpy.context.scene.render.fps,
                     "preview": "Renderable curves from imported armature pose; no retarget"}


def gltf(name):
    path = ROOT / "khronos" / name / f"{name}.glb"
    result = bpy.ops.import_scene.gltf(filepath=str(path))
    assert "FINISHED" in result and meshes()
    return meshes(), {"file": path.name, "mesh_objects": len(meshes()), "blender_up": "+Z"}


def blender_addon(name, parent):
    bpy.utils.refresh_script_paths()
    sys.path.insert(0, str(parent))
    errors = []
    module = addon_utils.enable(name, default_set=True, handle_error=lambda e: errors.append(str(e)))
    if not module:
        raise RuntimeError(f"{name} did not register: {'; '.join(errors)}")
    return module


def tension():
    mod = blender_addon("mesh_tension", ROOT / "mesh-tension")
    assert hasattr(bpy.types.Mesh, "tension_props")
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    obj = bpy.context.object
    obj.scale = (1, .8, 1.22)
    obj.data.materials.append(material("Registration witness", (.3, .22, .64)))
    return [obj], {"registered": True, "module_version": mod.bl_info.get("version"),
                   "preview": "Registration only; witness mesh is not a processed tension map"}


def building():
    mod = blender_addon("building_tools", ROOT)
    result = bpy.ops.btools.add_floorplan()
    assert "FINISHED" in result and meshes()
    obj = bpy.context.object
    obj.data.materials.append(material("Floor plan", (.16, .52, .48)))
    obj.modifiers.new("Preview thickness", "SOLIDIFY").thickness = .35
    return [obj], {"registered": True, "module_version": mod.bl_info.get("version"),
                   "preview": "Default add-on floorplan with preview-only Solidify"}


def audio():
    folder = ROOT / "oculus-foley" / "wav"
    files = sorted(folder.glob("*.wav"))
    assert len(files) == 43
    longest = max(files, key=lambda f: f.stat().st_size)
    for path in files:
        sound = bpy.data.sounds.load(str(path), check_existing=True)
        assert sound.filepath
        with wave.open(str(path)) as src:
            assert src.getframerate() == 48000 and src.getsampwidth() == 2 and src.getnframes()
    with wave.open(str(longest)) as src:
        samples = array("h", src.readframes(src.getnframes()))
    chunk = len(samples) // 160
    lines = []
    for i in range(160):
        sub = samples[i * chunk:(i + 1) * chunk]
        x = i / 80 - 1
        lines.append(((x, 0, min(sub) / 32768), (x, 0, max(sub) / 32768)))
    wave_obj = curve_segments("Original WAV amplitude", lines, .004,
                              material("Audio waveform", (1, .39, .10)))
    return [wave_obj], {"loaded": len(files), "rate_hz": 48000, "bits": 16,
                        "preview": f"Measured amplitude waveform: {longest.name}"}


def check_setup(slug):
    status = OUT / f"{slug}-setup.status"
    if not status.is_file() or status.read_text().strip() != "0":
        log = OUT / f"{slug}-setup.log"
        detail = (log.read_text(errors="replace")[-1600:] if log.is_file() else "No setup log")
        raise RuntimeError(f"{slug} setup did not complete:\n{detail}")


def molecularnodes():
    check_setup("molecularnodes")
    import urllib.request
    mod = importlib.import_module("bl_ext.user_default.molecularnodes")
    path = OUT / "1BNA.pdb"
    if not path.is_file():
        with urllib.request.urlopen("https://files.rcsb.org/download/1BNA.pdb", timeout=30) as response:
            path.write_bytes(response.read())
    assert path.read_bytes().startswith(b"HEADER")
    pdb = importlib.import_module(f"{mod.__name__}.entities.molecule").PDB(path)
    obj = pdb.create_object(name="1BNA double-stranded DNA", style="ball_and_stick")
    if not isinstance(obj, bpy.types.Object):
        obj = pdb.object
    assert obj is not None and pdb.n_atoms > 0
    return [obj], {"pdb": "1BNA", "atoms": pdb.n_atoms, "style": "ball_and_stick"}


def flip():
    check_setup("flip-fluids")
    parent = Path(os.environ["KW_SMOKE_CACHE"]) / f"flip-{FLIP_REF}"
    mod = blender_addon("flip_fluids_addon", parent)
    libraries = sorted(str(f.relative_to(parent)) for f in parent.rglob("*.so"))
    bpy.ops.mesh.primitive_cube_add(size=2)
    obj = bpy.context.object
    assert hasattr(obj, "flip_fluid") and libraries
    obj.flip_fluid.is_active = True
    obj.flip_fluid.object_type = "TYPE_DOMAIN"
    assert obj.flip_fluid.object_type == "TYPE_DOMAIN"
    # This is the domain cage, explicitly not a baked fluid result.
    obj.modifiers.new("Domain cage", "WIREFRAME").thickness = .035
    obj.data.materials.append(material("Domain cage", (.12, .61, .81)))
    return [obj], {"registered": True, "module_version": mod.bl_info.get("version"),
                   "compiled_libraries": libraries, "preview": "Domain cage only; no liquid bake"}


def run(slug, label, function, view=(2.1, -3.5, 1.7), enabled=True):
    item = {"slug": slug, "label": label}
    try:
        if not enabled:
            item.update(status="skipped", detail="Optional feature disabled")
        else:
            reset()
            subjects, details = function()
            render(slug, subjects, view)
            item.update(status="passed", details=details, still=f"{slug}.png")
    except Exception as exc:
        traceback.print_exc()
        item.update(status="failed", detail=f"{type(exc).__name__}: {exc}")
    REPORT["items"].append(item)
    (OUT / "report.json").write_text(json.dumps(REPORT, indent=2) + "\n")


assert bpy.app.version == (4, 2, 3), bpy.app.version
run("neck", "BodyParts3D / cervical spine and arteries", lambda: body(True), view=(3, -2, .45))
run("jaw", "BodyParts3D / jaw, gingiva and teeth", lambda: body(False))
run("hold", "HOLD / standing reach", lambda: motion("HOLD"))
run("kinemiq", "KinemiQ / sit down", lambda: motion("KinemiQ"))
for asset in ("MosquitoInAmber", "Lantern", "Avocado", "ToyCar", "SheenChair"):
    run(asset.lower(), f"Khronos / {asset}", lambda: gltf(asset))
run("mesh-tension", "mesh-tension / registration witness", tension)
run("building-tools", "Building Tools / default floorplan", building)
run("oculus-foley", "Oculus foley / real waveform", audio, view=(0, -1, 0))
run("molecularnodes", "MolecularNodes / 1BNA DNA", molecularnodes,
    enabled=os.environ.get("KW_SMOKE_MN", "false") == "true")
run("flip-fluids", "FLIP Fluids / compiled domain cage", flip,
    enabled=os.environ.get("KW_SMOKE_FLIP", "false") == "true")
