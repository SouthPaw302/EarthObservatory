"""Build a source-bound technical flight proof using the existing GodRender runtime."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from scripts.render_studio import PIN, ROOT
from scripts.build_terrain_tile import digest

CLOSURE = ("project.godot", "earth.tscn", "earth.gd", "live_diffusion.gd",
           "navigator/terrain.gd", "navigator/space.gd", "navigator/globe.gdshader",
           "navigator/stars.gdshader", "navigator/terrain/tile.json",
           "navigator/terrain/near.glb.bin", "navigator/terrain/far.glb.bin")


def render(engine, out):
    found = subprocess.check_output(["git", "-C", str(engine), "rev-parse", "HEAD"],text=True).strip()
    if found != PIN:
        raise ValueError("Unreviewed GodRender revision")
    sys.path.insert(0, str(engine.resolve()))
    from render.godrender_runtime import SCHEMA, render_one

    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as path:
        root = Path(path)
        project = root / "projects" / "terrain-flight" / "godot"
        hashes = {}
        for name in CLOSURE:
            data = (ROOT/"godot"/name).read_bytes()
            hashes[name] = digest(data)
            target = project/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        settings = project/"project.godot"
        text = settings.read_text()
        if "[display]" not in text:
            text += "\n[display]\n\nwindow/size/viewport_width=960\nwindow/size/viewport_height=540\n"
            settings.write_text(text)
            hashes["project.godot"] = digest(settings.read_bytes())
        source = "navigator/terrain/tile.json"
        tile = json.loads((project/source).read_bytes())
        for filename, metadata in tile["outputs"].items():
            if hashes["navigator/terrain/"+filename] != metadata["sha256"]:
                raise ValueError("The tile does not attest its actual meshes")
        asset = "navigator/terrain/near.glb.bin"
        shot = dict(id="asheville-flight", mode="godot",
                    scene="projects/terrain-flight/godot/earth.tscn",seconds=6,fx_ids=[],
                    godot_parameters={"classification":"terrain_visualization"},
                    godot_inputs={key:dict(path=str((project/name).relative_to(root)),sha256=hashes[name])
                                  for key,name in (("source",source),("clean",asset))})
        result = render_one(dict(schema=SCHEMA,fps=24,width=960,height=540,shots=[shot]),
                            shot, root, out, scene_root=root)
    if (result.get("source_main_sha") != PIN or result.get("frames") != 144 or
            not result.get("godot_pre_fx_moving_frames") or result.get("source_sha256") != hashes[source]):
        raise ValueError("Unverified camera motion, source, or renderer")
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg required to extract the exact-clip still")
    clip, still = out/"asheville-flight.mp4", out/"asheville-flight.png"
    subprocess.run(["ffmpeg","-v","error","-y","-ss","4.8","-i",str(clip),"-frames:v","1",str(still)],check=True,timeout=45)
    (out/"flight-render.json").write_text(json.dumps(dict(
        schema="earthobs.terrain-flight-proof.v1", scene_sha256=hashes, technical=result,
        assets={file.name:digest(file.read_bytes()) for file in (clip,still)},
        classification="scientific_elevation_with_illustrative_style", review="technical_candidate"
    ),indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--godrender",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    args = cli.parse_args()
    render(args.godrender,args.out)
