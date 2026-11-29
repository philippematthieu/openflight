# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""Export a shot's 3D trajectory as a standalone HTML file (three.js via CDN).

Usage: uv run python scripts/analysis/export_trajectory_html.py <session.jsonl> <shot_number> [out.html]
"""
import json
import sys

from openflight.ballistics import LaunchConditions, simulate
from openflight.rolling_buffer.processor import RollingBufferProcessor
from openflight.rolling_buffer.types import IQCapture

HTML_TEMPLATE = """<!doctype html>
<html><head><meta charset="utf-8"><title>Trajectory shot {shot}</title>
<script type="importmap">{{ "imports": {{ "three": "https://unpkg.com/three@0.170.0/build/three.module.js" }} }}</script>
<style>body{{margin:0;background:#0b1020;color:#eee;font-family:sans-serif}} #c{{width:100vw;height:100vh}}</style>
</head><body><div id="c"></div>
<script type="module">
import * as THREE from 'three';
const pts = {points};
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(45, innerWidth/innerHeight, 0.1, 5000);
const r = new THREE.WebGLRenderer({{antialias:true}}); r.setSize(innerWidth, innerHeight); document.getElementById('c').appendChild(r.domElement);
const v = pts.map(p => new THREE.Vector3(p[1], p[3], -p[2]));
scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(new THREE.CatmullRomCurve3(v).getPoints(300)), new THREE.LineBasicMaterial({{color:0x00d26a}})));
scene.add(new THREE.GridHelper(500, 25, 0x1d2b45, 0x1d2b45));
const mx = Math.max(...v.map(p=>p.x), 1); cam.position.set(mx*0.4, mx*0.45, mx*0.9); cam.lookAt(mx*0.5, 0, 0);
r.render(scene, cam); addEventListener('resize', () => {{ cam.aspect = innerWidth/innerHeight; cam.updateProjectionMatrix(); r.setSize(innerWidth, innerHeight); }});
</script></body></html>
"""


def main():
    path = sys.argv[1]
    want = int(sys.argv[2])
    out = sys.argv[3] if len(sys.argv) > 3 else f"trajectory_shot_{want}.html"

    with open(path) as f:
        for line in f:
            rec = json.loads(line)
            if rec.get("type") == "rolling_buffer_capture" and rec.get("shot_number") == want:
                iq = IQCapture(sample_time=rec["sample_time"], trigger_time=rec["trigger_time"],
                               i_samples=rec["i_samples"], q_samples=rec["q_samples"])
                res = RollingBufferProcessor(sample_rate=30000).process_capture(iq)
                la_v = res.capture and None  # placeholder; launch angle from K-LD7 not in this record
                # Use shot metadata for launch angle if present, else typical driver loft
                launch = rec.get("launch_angle_vertical") or 12.0
                cond = LaunchConditions(
                    ball_speed_mph=res.ball_speed_mph,
                    launch_angle_v=launch,
                    launch_angle_h=0.0,
                    spin_rpm=(res.spin.spin_rpm if res.spin else 2700),
                    spin_axis_deg=0.0,
                    spin_source="measured",
                )
                traj = simulate(cond)
                pts = [[round(p.t, 3), round(p.x, 2), round(p.y, 2), round(p.z, 2)] for p in traj.points]
                html = HTML_TEMPLATE.replace("{shot}", str(want)).replace("{points}", json.dumps(pts))
                with open(out, "w") as fh:
                    fh.write(html)
                print(f"Saved: {out} ({len(pts)} points, carry={traj.carry_yards:.0f} yd)")
                return
    print(f"shot {want} not found in {path}")


if __name__ == "__main__":
    main()
