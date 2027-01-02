# ================= light =================
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;n=w.node_tree;bg=n.nodes['Background'];tc=n.nodes.new('ShaderNodeTexCoord');sp=n.nodes.new('ShaderNodeSeparateXYZ');rp=n.nodes.new('ShaderNodeValToRGB');n.links.new(tc.outputs['Generated'],sp.inputs[0]);n.links.new(sp.outputs[2],rp.inputs[0]);n.links.new(rp.outputs[0],bg.inputs[0]);rp.color_ramp.elements[0].color=lin('#CFF0FF');rp.color_ramp.elements[1].color=lin('#3FA4F0');rp.color_ramp.elements[1].position=.55;bg.inputs[1].default_value=.85
l=bpy.data.lights.new('s','SUN');l.color=lin('#FFE9C4')[:3];l.energy=3.6;l.angle=rad(4);o=bpy.data.objects.new('s',l);col.objects.link(o);o.rotation_euler=(rad(48),0,rad(-34))
rig=empty()
def area(c,e,loc,to,size):
    l=bpy.data.lights.new('a','AREA');l.color=lin(c)[:3];l.energy=e;l.size=size;o=bpy.data.objects.new('a',l);col.objects.link(o);o.parent=rig;o.location=loc;o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();return o
key_l=area('#FFF2DC',120,(-1.5,-7,3.5),(0,0,2.4),4);rim_l=area('#9ADCFF',260,(3.4,2.6,4.6),(0,0,3),2)
cd=bpy.data.cameras.new('c');cd.sensor_fit='VERTICAL';cd.sensor_height=36;cam=bpy.data.objects.new('c',cd);col.objects.link(cam);sc.camera=cam
