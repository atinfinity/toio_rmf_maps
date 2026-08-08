#!/usr/bin/env python3
# Copyright 2026
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Verify that generated RMF nav graphs align with the Nav2 map frame.

The identity-transform design (RMF frame == Nav2 map frame) only holds when

    y_nav2 = origin_y + (image_height_px - y_px) * resolution
    y_rmf  = -y_px * scale

are equal for every pixel, which requires

    scale == resolution  and  origin == [0, -image_height_px * resolution]

together with x_rmf = x_px * scale == x_px * resolution = x_nav2.

This script checks, for each <name>.building.yaml in maps/:
  1. the measurement-derived scale equals the Nav2 map resolution
  2. the Nav2 map origin matches [0, -H * resolution, 0]
  3. every generated nav graph vertex equals the expected Nav2 map
     coordinate of its building.yaml pixel position (within TOLERANCE)
  4. the floorplan image is pixel-identical to the toio_navigation map image

Run standalone or via pytest (ament_add_pytest_test).
"""

import math
import os
import pathlib
import sys

import yaml

TOLERANCE = 0.005  # [m] allowed deviation per vertex

MAPS_DIR = pathlib.Path(__file__).resolve().parent.parent / 'maps'

# building.yaml name -> corresponding Nav2 map yaml in toio_navigation
NAV2_MAP_FOR = {
    'toio_a3': 'toio_a3_map.yaml',
    'toio_a4': 'toio_a4_map.yaml',
}


def find_toio_navigation_maps():
    """Locate toio_navigation's maps directory (source tree or install)."""
    candidates = [
        pathlib.Path(__file__).resolve().parents[2]
        / 'toio_navigation' / 'maps',
    ]
    try:
        from ament_index_python.packages import get_package_share_directory
        candidates.append(
            pathlib.Path(get_package_share_directory('toio_navigation'))
            / 'maps')
    except Exception:
        pass
    for c in candidates:
        if c.is_dir():
            return c
    raise FileNotFoundError('toio_navigation maps directory not found')


def image_size(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


def load_nav_graph(map_name):
    """Return the generated nav graph dict for map_name, or None."""
    build_dir = os.environ.get('TOIO_RMF_MAPS_BUILD_DIR')
    candidates = []
    if build_dir:
        candidates.append(
            pathlib.Path(build_dir) / 'maps' / map_name / 'nav_graphs'
            / '0.yaml')
    try:
        from ament_index_python.packages import get_package_share_directory
        candidates.append(
            pathlib.Path(get_package_share_directory('toio_rmf_maps'))
            / 'maps' / map_name / 'nav_graphs' / '0.yaml')
    except Exception:
        pass
    for c in candidates:
        if c.is_file():
            with open(c) as f:
                return yaml.safe_load(f)
    return None


def check_map(building_yaml_path):
    map_name = building_yaml_path.stem.replace('.building', '')
    errors = []

    with open(building_yaml_path) as f:
        building = yaml.safe_load(f)
    level = building['levels']['L1']

    nav2_maps = find_toio_navigation_maps()
    with open(nav2_maps / NAV2_MAP_FOR[map_name]) as f:
        nav2 = yaml.safe_load(f)
    resolution = float(nav2['resolution'])
    origin = [float(v) for v in nav2['origin'][:2]]

    # 1. measurement scale == Nav2 resolution
    vertices = level['vertices']
    for m in level['measurements']:
        i, j, props = m[0], m[1], m[2]
        distance = float(props['distance'][1])
        dx = vertices[i][0] - vertices[j][0]
        dy = vertices[i][1] - vertices[j][1]
        pixel_dist = math.hypot(dx, dy)
        scale = distance / pixel_dist
        if abs(scale - resolution) > 1e-9:
            errors.append(
                f'{map_name}: measurement scale {scale} != Nav2 map '
                f'resolution {resolution}')

    # 2. Nav2 origin matches identity-transform requirement
    image_path = building_yaml_path.parent / level['drawing']['filename']
    width_px, height_px = image_size(image_path)
    expected_origin = [0.0, -height_px * resolution]
    if (abs(origin[0] - expected_origin[0]) > 1e-9
            or abs(origin[1] - expected_origin[1]) > 1e-9):
        errors.append(
            f'{map_name}: Nav2 origin {origin} != required '
            f'{expected_origin} for identity transform')

    # 3. nav graph vertices == expected Nav2 map coordinates
    nav_graph = load_nav_graph(map_name)
    if nav_graph is None:
        errors.append(
            f'{map_name}: generated nav graph not found (build the package '
            'first)')
    else:
        graph_vertices = nav_graph['levels']['L1']['vertices']
        named = {v[2].get('name'): (float(v[0]), float(v[1]))
                 for v in graph_vertices if v[2].get('name')}
        for v in vertices:
            x_px, y_px, name = float(v[0]), float(v[1]), v[3]
            if not name:
                continue
            expected = (x_px * resolution, -y_px * resolution)
            if name not in named:
                errors.append(f'{map_name}: vertex {name} missing from nav '
                              'graph')
                continue
            gx, gy = named[name]
            err = math.hypot(gx - expected[0], gy - expected[1])
            if err > TOLERANCE:
                errors.append(
                    f'{map_name}: vertex {name} at ({gx:.4f}, {gy:.4f}), '
                    f'expected ({expected[0]:.4f}, {expected[1]:.4f}), '
                    f'error {err * 1000:.1f} mm')

    # 4. floorplan image identical to toio_navigation's
    ours = image_path.read_bytes()
    theirs = (nav2_maps / nav2['image']).read_bytes()
    if ours != theirs:
        errors.append(
            f'{map_name}: floorplan {image_path.name} differs from '
            f'toio_navigation/{nav2["image"]}')

    return errors


def collect_building_yamls():
    return sorted(MAPS_DIR.glob('*/*.building.yaml'))


def test_alignment():
    all_errors = []
    for path in collect_building_yamls():
        all_errors.extend(check_map(path))
    assert not all_errors, '\n'.join(all_errors)


def main():
    failed = False
    for path in collect_building_yamls():
        errors = check_map(path)
        name = path.stem
        if errors:
            failed = True
            print(f'[FAIL] {name}')
            for e in errors:
                print(f'  - {e}')
        else:
            print(f'[OK] {name}: nav graph aligns with Nav2 map frame')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
