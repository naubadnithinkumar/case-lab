"""Original CaseLab props. Run with Blender 4.3+, not system Python.

blender --background --factory-startup --python scripts/render-props.py -- --only wallet
Omit --only to render the full collection. No third-party artwork or textures.
"""

import argparse
from array import array
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "public/assets/props"
TAU = math.tau
RNG = random.Random(142)


def material(name, color, roughness=.5, metallic=0, grain=85, bump=.025,
             transmission=0, alpha=1):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Transmission Weight"].default_value = transmission
    shader.inputs["Alpha"].default_value = alpha
    shader.inputs["IOR"].default_value = 1.46
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = grain
    noise.inputs["Detail"].default_value = 3
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .15
    ramp.color_ramp.elements[0].color = tuple(c * .34 for c in color) + (1,)
    ramp.color_ramp.elements[1].position = .85
    ramp.color_ramp.elements[1].color = tuple(color) + (1,)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    relief = nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = .42
    relief.inputs["Distance"].default_value = bump
    links.new(noise.outputs["Fac"], relief.inputs["Height"])
    links.new(relief.outputs["Normal"], shader.inputs["Normal"])
    if transmission == 0:
        rough = nodes.new("ShaderNodeMapRange")
        rough.inputs["To Min"].default_value = max(.08, roughness - .12)
        rough.inputs["To Max"].default_value = min(1, roughness + .20)
        links.new(noise.outputs["Fac"], rough.inputs["Value"])
        links.new(rough.outputs["Result"], shader.inputs["Roughness"])
    return mat


def palette():
    return {
        "leather": material("Weathered saddle leather", (.17, .061, .025), .53, grain=120, bump=.018),
        "darkleather": material("Oxblood leather", (.065, .018, .013), .48, grain=105, bump=.018),
        "brass": material("Patinated brass", (.46, .28, .09), .31, .82, grain=28, bump=.006),
        "steel": material("Brushed steel", (.36, .39, .40), .29, .9, grain=170, bump=.004),
        "black": material("Worn graphite", (.032, .036, .034), .4, .35, bump=.007),
        "rubber": material("Soft charcoal rubber", (.018, .02, .019), .78, bump=.012),
        "cream": material("Aged ivory paper", (.76, .68, .49), .88, grain=155, bump=.005),
        "paper": material("Warm paper", (.87, .83, .7), .86, grain=180, bump=.004),
        "ink": material("Faded ink", (.065, .075, .071), .82, bump=.001),
        "blue": material("Faded navy canvas", (.034, .065, .09), .91, grain=170, bump=.015),
        "stitch": material("Cotton stitches", (.42, .30, .17), .84, bump=.003),
        "glass": material("Old clear glass", (.92, .96, .93), .09, bump=.0003, transmission=1),
        "plastic": material("Bottle plastic", (.79, .9, .92), .18, bump=.0005, transmission=.94),
        "water": material("Water", (.69, .83, .83), .06, bump=.0001, transmission=1),
        "ceramic": material("Glazed cream ceramic", (.68, .65, .49), .21, grain=95, bump=.003),
        "coffee": material("Dried coffee", (.12, .045, .012), .3, bump=.002),
        "yellow": material("Evidence marker yellow", (.92, .56, .055), .5, bump=.006),
        "mud": material("Dry earth", (.115, .072, .038), .98, grain=100, bump=.024),
        "red": material("Worn burgundy", (.19, .035, .023), .65, bump=.008),
    }


M = {}


def finish(obj, mat, bevel=0):
    obj.data.materials.append(M[mat] if isinstance(mat, str) else mat)
    if bevel:
        mod = obj.modifiers.new("Soft worn edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod = obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def box(loc, size, mat, bevel=.025, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rotation)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat, bevel)


def sphere(loc, size, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc)
    obj = bpy.context.object
    obj.scale = size
    for face in obj.data.polygons:
        face.use_smooth = True
    return finish(obj, mat)


def cylinder(loc, radius, depth, mat, rotation=(0, 0, 0), vertices=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                      location=loc, rotation=rotation)
    obj = bpy.context.object
    for face in obj.data.polygons:
        face.use_smooth = True
    return finish(obj, mat, min(radius * .12, .012))


def tube(points, radius, mat, cyclic=False):
    curve = bpy.data.curves.new("Hand-shaped detail", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new("Detail", curve)
    bpy.context.collection.objects.link(obj)
    return finish(obj, mat)


def ring(loc, major, minor, mat, rotation=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                   major_segments=64, minor_segments=10,
                                   location=loc, rotation=rotation)
    obj = bpy.context.object
    obj.scale = scale
    for face in obj.data.polygons:
        face.use_smooth = True
    return finish(obj, mat)


def mesh(name, verts, faces, mat, solid=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    finish(obj, mat)
    if solid:
        mod = obj.modifiers.new("Material thickness", "SOLIDIFY")
        mod.thickness = solid
    return obj


def lathe(profile, mat, segments=80, offset=(0, 0, 0)):
    verts = [(offset[0] + r * math.cos(j * TAU / segments),
              offset[1] + r * math.sin(j * TAU / segments), offset[2] + z)
             for r, z in profile for j in range(segments)]
    faces = [(i * segments + j, i * segments + (j + 1) % segments,
              (i + 1) * segments + (j + 1) % segments, (i + 1) * segments + j)
             for i in range(len(profile) - 1) for j in range(segments)]
    obj = mesh("Turned surface", verts, faces, mat)
    for f in obj.data.polygons:
        f.use_smooth = True
    return obj


def text(body, loc, size=.09, mat="ink", rotation=(0, 0, 0), align="CENTER"):
    bpy.ops.object.text_add(location=loc, rotation=rotation)
    obj = bpy.context.object
    obj.data.body = body
    obj.data.size = size
    obj.data.align_x = align
    obj.data.extrude = .0002
    return finish(obj, mat)


def paper(w=1.3, h=1, loc=(0, 0, .025), mat="paper", curl=.02, crease=.01):
    n = 16
    verts = []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n - .5) * w, (j / n - .5) * h
            z = curl * ((2 * x / w) ** 4 + (2 * y / h) ** 4)
            z += crease * abs(math.sin(x * 13 + y * 8))
            verts.append((x + loc[0], y + loc[1], z + loc[2]))
    faces = [(j * (n + 1) + i, j * (n + 1) + i + 1,
              (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i)
             for j in range(n) for i in range(n)]
    return mesh("Creased sheet", verts, faces, mat, .002)


def writing(x, y, z, width=.7, rows=6, spacing=.065):
    for j in range(rows):
        end = width * RNG.uniform(.5, 1)
        points = [(x + i * end / 35, y - j * spacing + RNG.uniform(-.008, .008), z)
                  for i in range(36)]
        tube(points, .0024, "ink")


def stitching(x, y, w, h, z):
    for sign in (-1, 1):
        for i in range(26):
            px = x - w / 2 + i * w / 26
            tube([(px, y + sign * h / 2, z), (px + w / 50, y + sign * h / 2, z)],
                 .0028, "stitch")
        for i in range(15):
            py = y - h / 2 + i * h / 15
            tube([(x + sign * w / 2, py, z), (x + sign * w / 2, py + h / 30, z)],
                 .0028, "stitch")


def keys():
    ring((-.3, .18, .07), .22, .02, "steel")
    for x, y, angle in [(-.29, -.14, -.25), (.08, -.04, .23), (.32, .13, .57)]:
        parent = bpy.data.objects.new("Key orientation", None)
        bpy.context.collection.objects.link(parent)
        start = set(bpy.context.scene.objects)
        ring((0, 0, .06), .105, .035, "brass", scale=(1, 1.2, 1))
        box((0, -.30, .06), (.075, .44, .045), "brass", .009)
        for j in range(4):
            box((.048, -.38 + j * .06, .06), (.07, .034 + j % 2 * .013, .045), "brass", .004)
        for obj in set(bpy.context.scene.objects) - start:
            obj.parent = parent
        parent.location = (x, y, .01)
        parent.rotation_euler.z = angle


def wallet():
    box((0, 0, .09), (1.45, .94, .17), "darkleather", .07)
    box((0, .03, .19), (1.42, .86, .035), "leather", .045, (0, -.035, 0))
    stitching(0, .03, 1.29, .73, .217)
    box((.20, .43, .16), (.68, .15, .012), "cream", .008)
    box((.25, .48, .17), (.56, .11, .008), "blue", .008)
    text("C L", (.44, -.25, .218), .08, "brass")


def watch():
    for sign in (-1, 1):
        box((0, sign * .66, .05), (.36, .77, .075), "leather", .045)
        stitching(0, sign * .66, .28, .65, .092)
    for i in range(5):
        cylinder((0, -.45 - .1 * i, .093), .016, .003, "black")
    ring((0, 1.01, .10), .16, .025, "steel", scale=(1, .6, 1))
    cylinder((0, 0, .11), .35, .16, "steel")
    cylinder((0, 0, .198), .30, .015, "cream")
    for i in range(12):
        a = i * TAU / 12
        tube([(.25 * math.sin(a), .25 * math.cos(a), .211),
              (.275 * math.sin(a), .275 * math.cos(a), .211)], .007, "ink")
    tube([(0, .19, .22), (0, 0, .22), (.15, -.06, .22)], .012, "black")
    cylinder((0, 0, .23), .025, .02, "brass")
    cylinder((.36, 0, .11), .04, .065, "steel", (0, math.pi / 2, 0))
    ring((0, 0, .218), .315, .016, "brass")


def spectacles(broken=False):
    for x in (-.38, .38):
        points = [(x + .32 * math.cos(a), .23 * math.sin(a), .075) for a in [i * TAU / 70 for i in range(70)]]
        tube(points, .018, "brass" if broken else "black", True)
        if not broken:
            sphere((x, 0, .064), (.305, .215, .009), "black")
        else:
            mesh("Lens", [(x + .285 * math.cos(i * TAU / 48), .20 * math.sin(i * TAU / 48), .069) for i in range(48)],
                 [tuple(range(48))], "glass", .008)
    tube([(-.07, .04, .075), (0, .085, .10), (.07, .04, .075)], .016, "brass" if broken else "black")
    tube([(-.7, .07, .08), (-.76, .51, .08), (-.65, .67, .065)], .019, "brass" if broken else "black")
    tube([(.7, .07, .08), (.8, .37, .1 if broken else .08)], .019, "brass" if broken else "black")
    if broken:
        tube([(.92, -.25, .025), (1.04, -.03, .025), (.99, .06, .025)], .017, "brass")
        for points in [[(-.42, .17, .082), (-.31, .02, .082), (-.46, -.19, .082)],
                       [(-.31, .02, .083), (-.12, -.07, .083)], [(-.31, .02, .083), (-.57, -.07, .083)]]:
            tube(points, .003, "steel")


def handbag():
    box((0, 0, .52), (1.36, .54, .98), "darkleather", .16)
    box((0, -.015, 1.02), (1.29, .48, .095), "leather", .05)
    for y in (-.19, .19):
        tube([(-.43 + .86 * i / 40, y, 1.03 + .61 * math.sin(math.pi * i / 40)) for i in range(41)], .038, "leather")
        for x in (-.44, .44):
            ring((x, y, 1.01), .065, .012, "brass", (math.pi / 2, 0, 0))
    box((0, -.286, .69), (.22, .028, .16), "brass", .02)
    for x in (-.53, .53):
        tube([(x, -.279, .20), (x, -.28, .83)], .004, "stitch")


def briefcase():
    box((0, 0, .20), (1.75, 1.05, .37), "darkleather", .085)
    box((0, 0, .405), (1.76, 1.055, .065), "leather", .04)
    stitching(0, 0, 1.59, .89, .44)
    tube([(-.28, .54, .2), (-.28, .79, .2), (.28, .79, .2), (.28, .54, .2)], .045, "leather")
    for x in (-.55, .55):
        box((x, -.536, .29), (.19, .035, .16), "brass", .02)
        box((x, -.56, .29), (.06, .015, .07), "black", .005)
    for x in (-.80, .80):
        for y in (-.45, .45):
            sphere((x, y, .4), (.064, .06, .04), "brass")


def badge():
    box((0, 0, .025), (.90, 1.33, .045), "paper", .035)
    box((0, .45, .052), (.87, .26, .009), "blue", .008)
    text("VISITOR", (0, .414, .059), .11, "paper")
    box((-.18, .02, .054), (.32, .43, .006), "cream", .005)
    sphere((-.18, .08, .062), (.073, .026, .085), "ink")
    mesh("Portrait shoulders", [(-.31, -.16, .063), (-.27, -.04, .063), (-.08, -.04, .063), (-.04, -.16, .063)], [(0, 1, 2, 3)], "ink")
    text("CASELAB", (.18, .12, .061), .075)
    text("A. REED", (.18, -.03, .061), .055)
    for i in range(34):
        box((-.33 + i * .02, -.42, .057), (.006 + (i % 3) * .002, .13, .003), "ink", 0)
    ring((0, .7, .07), .08, .015, "steel", (math.pi / 2, 0, 0))
    tube([(0, .77, .08), (-.18, 1.38, .04), (.23, 1.49, .03), (.36, 1.2, .025), (0, .77, .08)], .025, "blue")


def glove():
    box((0, -.11, .08), (.63, .76, .14), "leather", .13)
    for i in range(4):
        x = -.23 + i * .155
        length = [.44, .56, .51, .38][i]
        sphere((x, .38 + length / 2 - .09, .09), (.077, length / 2, .068), "leather")
        tube([(x, .1, .155), (x, .38 + length - .17, .14)], .003, "stitch")
    obj = sphere((-.40, -.06, .08), (.115, .28, .072), "leather")
    obj.rotation_euler.z = -.55
    box((0, -.55, .06), (.57, .22, .10), "darkleather", .04)
    for x in (-.12, 0, .12):
        tube([(x, -.29, .157), (x, .18, .16)], .005, "stitch")


def cap():
    profile = [(.0, .67), (.16, .64), (.35, .55), (.49, .37), (.53, .13), (.53, .045)]
    lathe(profile, "blue")
    verts = [(0, -.22, .06)] + [(.63 * math.cos(a), -.28 + .67 * math.sin(a), .045 - .02 * math.cos(a) ** 2)
                                             for a in [math.pi + i * math.pi / 40 for i in range(41)]]
    mesh("Curved fabric peak", verts, [(0, i, i + 1) for i in range(1, 41)], "blue", .018)
    for a in [i * TAU / 6 for i in range(6)]:
        tube([(r * math.cos(a), r * math.sin(a), z + .004) for r, z in profile], .0035, "stitch")
    sphere((0, 0, .672), (.045, .045, .02), "blue")
    text("C", (0, -.492, .27), .16, "stitch", (math.pi / 2, 0, 0))


def mug():
    lathe([(.0, .025), (.32, .025), (.35, .1), (.37, .69), (.365, .74),
           (.325, .74), (.32, .12), (.0, .12)], "ceramic")
    ring((0, 0, .72), .345, .013, "coffee")
    cylinder((0, 0, .23), .319, .008, "coffee")
    tube([(.31 + .29 * math.sin(math.pi * i / 40), 0, .42 + .24 * math.cos(math.pi * i / 40))
          for i in range(41)], .055, "ceramic")
    tube([(.36, -.05, .69), (.365, -.05, .52), (.356, -.065, .45)], .009, "coffee")


def drinking_glass():
    lathe([(.0, .025), (.28, .025), (.285, .08), (.34, .82), (.33, .85),
           (.307, .85), (.26, .1), (.0, .1)], "glass")
    cylinder((0, 0, .32), .281, .41, "water")
    ring((0, 0, .85), .321, .007, "glass")
    for i in range(7):
        a = -.9 + .04 * i
        tube([(.338 * math.cos(a + j * .002), .338 * math.sin(a + j * .002), .56 + j * .004)
              for j in range(20)], .0013, "cream")


def bottle_cap():
    cylinder((0, 0, .08), .29, .15, "blue")
    for i in range(48):
        a = i * TAU / 48
        tube([(.291 * math.cos(a), .291 * math.sin(a), .025),
              (.291 * math.cos(a), .291 * math.sin(a), .14)], .004, "blue")
    ring((0, 0, .16), .245, .009, "blue")


def water_bottle():
    profile = [(.0, .025), (.22, .025), (.29, .08), (.30, .2), (.29, .31), (.30, .42),
               (.29, .53), (.30, .67), (.29, .92), (.28, 1.12), (.15, 1.30), (.13, 1.36),
               (.13, 1.52), (.11, 1.52), (.11, 1.33), (.26, 1.1), (.275, .13), (.0, .06)]
    lathe(profile, "plastic")
    lathe([(.0, .065), (.26, .065), (.272, .68), (.0, .68)], "water")
    for z in (.17, .29, .41, .98, 1.08):
        ring((0, 0, z), .291, .009, "plastic")
    lathe([(.299, .49), (.299, .86)], "paper")
    text("SPRING", (0, -.301, .69), .095, "blue", (math.pi / 2, 0, 0))
    text("W A T E R", (0, -.303, .59), .05, "blue", (math.pi / 2, 0, 0))
    cylinder((0, 0, 1.49), .145, .15, "blue")
    for i in range(36):
        a = i * TAU / 36
        tube([(.146 * math.cos(a), .146 * math.sin(a), 1.43),
              (.146 * math.cos(a), .146 * math.sin(a), 1.55)], .003, "blue")


def thermos():
    lathe([(.0, .025), (.29, .025), (.32, .09), (.32, 1.21), (.28, 1.28), (.0, 1.28)], "steel")
    cylinder((0, 0, .07), .325, .09, "black")
    cylinder((0, 0, 1.33), .325, .26, "black")
    ring((0, 0, 1.46), .29, .013, "steel")
    for z in (.32, .9):
        ring((0, 0, z), .321, .009, "black")


def flashlight():
    cylinder((0, 0, .16), .15, 1.2, "black", (0, math.pi / 2, 0))
    for i in range(24):
        x = -.41 + i * .035
        ring((x, 0, .16), .151, .005, "rubber", (0, math.pi / 2, 0))
    cylinder((.68, 0, .16), .25, .27, "black", (0, math.pi / 2, 0))
    cylinder((.821, 0, .16), .21, .015, "steel", (0, math.pi / 2, 0))
    cylinder((.833, 0, .16), .17, .01, "glass", (0, math.pi / 2, 0))
    sphere((.845, 0, .16), (.015, .055, .055), "cream")
    box((.36, -.02, .307), (.15, .12, .035), "rubber", .018)
    ring((-.62, 0, .16), .155, .018, "steel", (0, math.pi / 2, 0))


def umbrella():
    cylinder((0, 0, .12), .016, 1.72, "steel", (0, math.pi / 2, 0))
    for i in range(8):
        a = i * TAU / 8
        points = [(-.75, 0, .12), (-.51, .10 * math.cos(a), .12 + .10 * math.sin(a)),
                  (.22, .16 * math.cos(a), .18 + .16 * math.sin(a)), (.56, .08 * math.cos(a), .16 + .08 * math.sin(a))]
        tube(points, .046, "blue")
    box((.12, 0, .33), (.13, .22, .035), "leather", .01)
    tube([(.76, 0, .12), (.97, 0, .12), (1.07, .05, .12), (1.08, .16, .12),
          (1.0, .23, .12), (.91, .21, .12)], .04, "leather")


def tissues():
    box((0, 0, .23), (1.24, .69, .43), "cream", .02)
    for x in (-.58, .58):
        box((x, -.351, .23), (.055, .008, .34), "blue", .004)
    box((0, 0, .453), (.60, .12, .008), "ink", .05)
    mesh("Crumpled tissue", [(-.26, -.05, .46), (.25, -.04, .46), (.30, .03, .72),
                            (.14, .09, .86), (-.07, .04, .78), (-.32, .01, .91),
                            (-.35, -.01, .64), (.03, .06, .6)],
         [(0, 1, 7), (1, 2, 7), (2, 3, 7), (3, 4, 7), (4, 5, 7), (5, 6, 7), (6, 0, 7)], "paper", .002)


def note():
    paper(1.05, .88, curl=.10, crease=.055, mat="cream")
    # Writing follows a loose, irregular hand rather than a clean UI font.
    writing(-.34, .24, .115, .65, 5, .10)
    tube([(-.39, -.36, .13), (0, .04, .045), (.41, .34, .12)], .002, "stitch")


def envelope():
    paper(1.4, .84, mat="cream", curl=.008)
    paper(1.12, .74, (0, .21, .038), curl=.005)
    text("Dear Alex,", (0, .48, .053), .075)
    writing(-.43, .36, .054, .84, 3)
    mesh("Envelope pocket", [(-.70, -.42, .065), (.70, -.42, .065), (.70, .31, .065),
                             (0, -.08, .079), (-.70, .31, .065)], [(0, 1, 2, 3, 4)], "cream", .003)
    tube([(-.70, -.42, .071), (0, -.08, .082), (.70, -.42, .071)], .003, "stitch")
    mesh("Open envelope flap", [(-.7, .4, .035), (.7, .4, .035), (0, .93, .12)], [(0, 1, 2)], "cream", .003)


def newspaper():
    for i in range(4):
        paper(1.68, 1.14, (.004 * i, -.005 * i, .016 + i * .004), "cream", .015)
    text("THE EVENING RECORD", (0, .39, .073), .125)
    text("CITY EDITION   -   FICTIONAL ARCHIVE   -   No. 218", (0, .29, .071), .033)
    tube([(-.73, .26, .07), (.73, .26, .07)], .004, "ink")
    text("A QUIET NIGHT IN THE CITY", (0, .14, .071), .075)
    for col in range(4):
        writing(-.73 + col * .38, .01, .071, .31, 12, .035)


def receipt():
    paper(.60, 1.38, mat="paper", curl=.065, crease=.006)
    text("CORNER STORE", (0, .47, .095), .066)
    for i, line in enumerate(["18 DEC   18:42", "WATER       2.50", "COFFEE      3.00", "TOTAL       5.50", "CARD  ****  0418", "THANK YOU"]):
        text(line, (0, .31 - i * .13, .062 if i < 4 else .076), .045)
    for i in range(22):
        box((-.22 + i * .02, -.53, .099), (.007, .11, .002), "ink", 0)


def papers():
    for i in range(5):
        start = set(bpy.context.scene.objects)
        paper(1.0, 1.25, (0, 0, .025 + i * .014), curl=.015)
        writing(-.35, .39, .065 + i * .014, .68, 7)
        parent = bpy.data.objects.new("Loose page", None)
        bpy.context.collection.objects.link(parent)
        for obj in set(bpy.context.scene.objects) - start - {parent}:
            obj.parent = parent
        parent.location.x = -.3 + .15 * i
        parent.rotation_euler.z = -.3 + .15 * i


def photograph():
    # Original fictional landscape; two irregular halves, not a downloaded photo.
    torn = [(-.04 + RNG.uniform(-.025, .025), -.49 + j * .098) for j in range(11)]
    for sign in (-1, 1):
        dx = sign * .055
        boundary = ([(-.70, -.49), (-.70, .49)] + list(reversed(torn)) if sign < 0
                    else torn + [(.70, .49), (.70, -.49)])
        mesh("Torn photograph backing", [(x + dx, y, .03) for x, y in boundary],
             [tuple(range(len(boundary)))], "paper", .008)
        xmin, xmax = (-.65, -.08) if sign < 0 else (.08, .65)
        mesh("Muted photographic sky", [(xmin + dx, -.40, .037), (xmax + dx, -.4, .037),
                                        (xmax + dx, .40, .037), (xmin + dx, .40, .037)], [(0, 1, 2, 3)], "blue")
        mesh("Landscape silhouette", [(xmin + dx, -.40, .04), (xmax + dx, -.4, .04),
                                       (xmax + dx, -.05, .04), ((xmin + xmax) / 2 + dx, .25, .04),
                                       (xmin + dx, .02, .04)], [(0, 1, 2, 3, 4)], "ink")


def pen():
    cylinder((0, 0, .055), .045, 1.21, "black", (0, math.pi / 2, 0))
    cylinder((-.44, 0, .055), .051, .32, "steel", (0, math.pi / 2, 0))
    tube([(-.57, -.01, .105), (-.47, -.03, .13), (-.22, -.03, .125)], .009, "steel")
    mesh("Pen nib", [(.59, -.035, .028), (.59, .035, .028), (.59, .035, .085),
                     (.59, -.035, .085), (.79, 0, .055)],
         [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "brass")
    ring((.36, 0, .055), .047, .007, "brass", (0, math.pi / 2, 0))


def usb():
    box((-.14, 0, .075), (.85, .39, .14), "black", .055)
    box((.45, 0, .075), (.39, .28, .09), "steel", .012)
    for x in (.39, .52):
        box((x, 0, .124), (.064, .10, .003), "ink", .005)
    text("16 GB", (-.15, -.045, .149), .075, "paper")
    ring((-.58, 0, .075), .072, .014, "steel")


def handgun():
    # Inert, exterior-only stage prop: no internal or functional components.
    box((0, 0, .15), (1.16, .19, .22), "black", .035)
    box((-.04, 0, .284), (1.26, .205, .115), "steel", .023)
    box((-.48, -.10, .105), (.31, .46, .19), "rubber", .04, (0, 0, -.28))
    for i in range(7):
        box((-.45 + i * .025, -.104, .35), (.009, .008, .055), "black", .002)
    tube([(-.31, -.10, .10), (-.16, -.38, .10), (.17, -.38, .10), (.24, -.1, .10)], .022, "black")
    for x in (-.53, .47):
        box((x, 0, .363), (.045, .06, .04), "black", .006)
    for j in range(4):
        tube([(-.60, -.22 - j * .055, .209), (-.37, -.28 - j * .055, .209)], .004, "black")


def casing():
    cylinder((0, 0, .11), .105, .58, "brass", (0, math.pi / 2, 0))
    cylinder((-.30, 0, .11), .118, .025, "brass", (0, math.pi / 2, 0))
    cylinder((.294, 0, .11), .080, .004, "ink", (0, math.pi / 2, 0))
    ring((.295, 0, .11), .094, .011, "brass", (0, math.pi / 2, 0))
    ring((-.26, 0, .11), .103, .006, "black", (0, math.pi / 2, 0))


def glass_shards():
    for i in range(17):
        x, y = RNG.uniform(-.65, .65), RNG.uniform(-.43, .43)
        r = RNG.uniform(.055, .21)
        verts = [(x + r * math.cos(a), y + r * math.sin(a), .018 + RNG.uniform(0, .018))
                 for a in [RNG.uniform(0, .3) + j * TAU / 3 for j in range(3)]]
        mesh("Glass fragment", verts, [(0, 1, 2)], "glass", .009)
        tube(verts + [verts[0]], .0025, "glass")


def shoeprint():
    # Disconnected, irregular tread deposits preserve transparency between marks.
    for y, width in [(-.58, .24), (-.47, .28), (.0, .29), (.13, .34), (.26, .37), (.39, .37), (.51, .32), (.61, .22)]:
        for sign in (-1, 1):
            for j in range(3):
                x = sign * (.035 + j * width / 3)
                box((x + RNG.uniform(-.009, .009), y, .006), (width / 3 - .013, .066, .008),
                    "mud", .012, (0, 0, sign * -.20))
    for _ in range(80):
        x, y = RNG.uniform(-.42, .42), RNG.uniform(-.69, .7)
        if abs(x) < .28:
            sphere((x, y, .004), (.008, .014, .002), "mud")


def mud_trail():
    for i in range(75):
        t = RNG.uniform(-1, 1)
        x = t * 1.2
        y = math.sin(t * 3) * .21 + RNG.gauss(0, .15)
        r = RNG.uniform(.012, .07) * (1.2 - abs(t) * .5)
        sphere((x, y, .004), (r, r * RNG.uniform(.5, 1.4), .004), "mud")


def wastebasket():
    # Model upright, then tip the entire basket onto its side.
    start = set(bpy.context.scene.objects)
    for z in (.04, .09, 1.06, 1.11):
        ring((0, 0, z), .34 + z * .085, .016, "black")
    for z in [i * .06 for i in range(1, 19)]:
        ring((0, 0, z), .34 + z * .085, .004, "steel")
    for i in range(48):
        a = i * TAU / 48
        tube([((.34 + z * .085) * math.cos(a + z * .65),
               (.34 + z * .085) * math.sin(a + z * .65), z) for z in [j * .055 for j in range(21)]], .004, "steel")
    cylinder((0, 0, .035), .34, .035, "black")
    parent = bpy.data.objects.new("Overturned basket", None)
    bpy.context.collection.objects.link(parent)
    for obj in set(bpy.context.scene.objects) - start - {parent}:
        obj.parent = parent
    parent.rotation_euler.y = math.pi / 2
    parent.location = (-.60, 0, .44)
    for i in range(4):
        obj = paper(.46, .42, (.57 + i * .15, -.2 + RNG.random() * .5, .02), curl=.07, crease=.03)
        obj.rotation_euler.z = RNG.uniform(-.4, .4)


def marker():
    angle = math.atan2(.82, .39)
    mesh("Folded evidence tent", [(-.46, -.39, .025), (.46, -.39, .025), (.46, 0, .845),
                                 (-.46, 0, .845), (-.46, .39, .025), (.46, .39, .025)],
         [(0, 1, 2, 3), (3, 2, 5, 4)], "yellow", .012)
    text("7", (0, -.26, .33), .39, "ink", (angle, 0, 0))
    text("EVIDENCE", (0, -.367, .12), .075, "ink", (angle, 0, 0))


def evidence_bag():
    # Thin crinkled plastic with a solid label; no opaque background plane.
    plastic = material("Evidence pouch film", (.86, .9, .84), .22, grain=6, bump=.009, transmission=.92)
    paper(1.12, 1.49, mat=plastic, curl=.026, crease=.02)
    paper(1.10, 1.46, (0, 0, .043), plastic, curl=.018, crease=.014)
    for x in (-.53, .53):
        tube([(x, -.70, .057), (x, .69, .057)], .012, plastic)
    box((0, .62, .08), (1.08, .045, .018), "red", .004)
    box((0, -.035, .086), (.83, .72, .005), "paper", .003)
    text("EVIDENCE", (0, .18, .091), .105)
    for i, line in enumerate(["CASE No.  024-018", "ITEM: ______________", "DATE: ______________", "COLLECTED BY: ______"]):
        text(line, (0, .045 - i * .105, .092), .047)
    for x in (-.49, .49):
        tube([(x, -.66, .065), (x * .8, -.3, .09), (x, .15, .07), (x * .86, .53, .08)], .003, plastic)


def brush():
    cylinder((0, 0, .12), .055, 1.0, "leather", (0, math.pi / 2, 0))
    cylinder((.55, 0, .12), .09, .22, "steel", (0, math.pi / 2, 0))
    for i in range(145):
        a, r = RNG.random() * TAU, math.sqrt(RNG.random()) * .085
        y, z = math.cos(a) * r, .12 + math.sin(a) * r
        tube([(.65, y, z), (.94 + RNG.uniform(-.055, .055), y * 1.7, .13 + (z - .12) * 1.7)], .0035, "rubber")
    ring((-.51, 0, .12), .035, .008, "brass", (0, math.pi / 2, 0))


def ruler():
    box((0, 0, .018), (2.1, .30, .025), "cream", .012)
    for i in range(101):
        x = -.98 + i * .0196
        length = .13 if i % 10 == 0 else .085 if i % 5 == 0 else .045
        box((x, .13 - length / 2, .032), (.0025, length, .001), "ink", 0)
        if i % 10 == 0:
            text(str(i // 10), (x, -.065, .033), .057)
    text("CASELAB  /  cm", (.62, -.125, .033), .033)


PROPS = {
    "key-ring": keys, "wallet": wallet, "wristwatch": watch,
    "broken-spectacles": lambda: spectacles(True), "sunglasses": spectacles,
    "handbag": handbag, "briefcase": briefcase, "id-badge": badge,
    "glove": glove, "baseball-cap": cap, "coffee-mug": mug,
    "drinking-glass": drinking_glass, "water-bottle": water_bottle,
    "bottle-cap": bottle_cap, "thermos": thermos, "flashlight": flashlight,
    "umbrella": umbrella, "tissue-box": tissues, "crumpled-note": note,
    "open-envelope": envelope, "newspaper": newspaper, "receipt": receipt,
    "scattered-papers": papers, "torn-photograph": photograph,
    "pen": pen, "usb-drive": usb, "handgun": handgun,
    "spent-casing": casing, "broken-glass": glass_shards,
    "shoeprint": shoeprint, "mud-trail": mud_trail,
    "overturned-wastebasket": wastebasket, "evidence-marker": marker,
    "evidence-bag": evidence_bag, "fingerprint-brush": brush,
    "measuring-ruler": ruler,
}
ACTIVE_PROPS = [name for name in PROPS if name not in {"baseball-cap", "handgun", "umbrella", "shoeprint"}]


def light(loc, energy, size, color, target):
    data = bpy.data.lights.new("Softbox", "AREA")
    data.energy, data.shape, data.size, data.color = energy, "DISK", size, color
    obj = bpy.data.objects.new("Softbox", data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def setup(args):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    M.clear()
    M.update(palette())
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.max_bounces = 8
    scene.render.resolution_x = args.size
    scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.quality = 95
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.65
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.48, .52, .56, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .38
    return scene


def frame(scene, decal):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    corners = []
    for obj in scene.objects:
        if obj.type in {"MESH", "CURVE", "FONT"}:
            evaluated = obj.evaluated_get(depsgraph)
            # Evaluated curve bounds in Blender 4.3 can include a one-unit
            # radius even for millimetre-wide stitches. Measure real geometry.
            geometry = evaluated.to_mesh()
            corners.extend(evaluated.matrix_world @ v.co for v in geometry.vertices)
            evaluated.to_mesh_clear()
    low = Vector(tuple(min(c[i] for c in corners) for i in range(3)))
    high = Vector(tuple(max(c[i] for c in corners) for i in range(3)))
    center = (low + high) / 2
    span = max(high - low)
    camera_data = bpy.data.cameras.new("Prop camera")
    camera = bpy.data.objects.new("Prop camera", camera_data)
    bpy.context.collection.objects.link(camera)
    direction = Vector((.45, -.72, 1.6) if decal else (.48, -.85, .79)).normalized()
    camera.location = center + direction * span * 5
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    rotation = camera.rotation_euler.to_matrix().transposed()
    local = [rotation @ (c - center) for c in corners]
    extent = max(max(p.x for p in local) - min(p.x for p in local),
                 max(p.y for p in local) - min(p.y for p in local))
    camera_data.ortho_scale = extent * 1.17
    camera_data.lens = 60
    scene.camera = camera
    light(center + Vector((-2.5, -3.2, 4)) * span, 420 * span ** 2, 3 * span, (1, .79, .57), center)
    light(center + Vector((3, -1, 2.4)) * span, 190 * span ** 2, 2.5 * span, (.64, .79, 1), center)
    light(center + Vector((0, 3, 3.5)) * span, 360 * span ** 2, 2 * span, (1, .94, .80), center)
    # No ground plane: broad baked shadows create large invisible sprite bounds
    # and look wrong when a prop is placed on a desk instead of the floor.


def trim(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    w, h = image.size
    data = array("f", [0]) * (w * h * 4)
    image.pixels.foreach_get(data)
    xs, ys = [], []
    for y in range(h):
        for x in range(w):
            if data[(y * w + x) * 4 + 3] > .025:
                xs.append(x)
                ys.append(y)
    if not xs:
        raise RuntimeError(f"Empty render: {path.name}")
    pad = 10
    x0, x1 = max(0, min(xs) - pad), min(w, max(xs) + pad + 1)
    y0, y1 = max(0, min(ys) - pad), min(h, max(ys) + pad + 1)
    pixels = array("f")
    for y in range(y0, y1):
        pixels.extend(data[(y * w + x0) * 4:(y * w + x1) * 4])
    cropped = bpy.data.images.new("Trimmed transparent prop", width=x1 - x0, height=y1 - y0, alpha=True)
    cropped.pixels.foreach_set(pixels)
    cropped.file_format = "WEBP"
    cropped.filepath_raw = str(path)
    cropped.save()
    result = {"width": x1 - x0, "height": y1 - y0}
    bpy.data.images.remove(image)
    bpy.data.images.remove(cropped)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", choices=ACTIVE_PROPS)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--size", type=int, default=640)
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    OUTPUT.mkdir(parents=True, exist_ok=True)
    manifest_path = OUTPUT / "render-manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest = {name: dimensions for name, dimensions in manifest.items() if name in ACTIVE_PROPS}
    for name in args.only or ACTIVE_PROPS:
        path = OUTPUT / f"{name}.webp"
        if args.skip_existing and path.exists():
            continue
        RNG.seed(142 + list(PROPS).index(name))
        scene = setup(args)
        PROPS[name]()
        bpy.context.view_layer.update()
        frame(scene, name in {"shoeprint", "mud-trail"})
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        manifest[name] = trim(path)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        print(f"PROP_COMPLETE {name} {manifest[name]}", flush=True)


if __name__ == "__main__":
    main()
