"""Physically scaled Blender detail with a direct, portable glTF base colour for every finish."""
import bpy

# Linear light reflectance, perceptual roughness, metallic weight
FINISHES={
    'ashlar0':((.673,.605,.506),.68,0),
    'ashlar1':((.693,.626,.523),.65,0),
    'ashlar2':((.658,.589,.496),.70,0),
    'stone':((.734,.689,.605),.62,0),
    'limestone':((.793,.765,.677),.6,0),
    'plinth':((.357,.331,.295),.61,0),
    'joint':((.158,.145,.13),.87,0),
    'paving':((.467,.456,.426),.75,0),
    'road':((.18,.184,.182),.89,0),
    'soffit':((.515,.538,.531),.75,0),
    'metal':((.256,.294,.314),.32,.65),
    'silver':((.689,.712,.72),.32,.53),
    'steel':((.493,.527,.55),.255,.77),
    'zinc':((.303,.348,.378),.51,.51),
    'light':((.824,.804,.694),.25,.09),
    'tablet':((.119,.044,.034),.265,.085),
    'gold':((.875,.573,.223),.315,.82),
    'red':((.581,.052,.037),.341,.24),
    'rubber':((.043,.048,.051),.867,0),
    'reveal':((.091,.098,.105),.48,.32),
    'spandrel':((.226,.343,.439),.31,.37),
    'neck':((.1,.165,.21),.168,.34),
    'core':((.12,.14,.153),.82,0),
    'glazing':((.276,.488,.626),.106,.205),
    'clerestory':((.369,.54,.608),.23,.241),
    'basin':((.045,.096,.075),.77,0),
    'water':((.037,.132,.123),.093,.165),
}


def microfinish(mat,frequency,amplitude,depth):
    nt=mat.node_tree
    bsdf=nt.nodes['Principled BSDF']
    uv=nt.nodes.new('ShaderNodeTexCoord')
    tex=nt.nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value=frequency
    tex.inputs['Detail'].default_value=3.5
    tex.inputs['Roughness'].default_value=.62
    amp=nt.nodes.new('ShaderNodeMapRange')
    base=bsdf.inputs['Roughness'].default_value
    amp.inputs['To Min'].default_value=max(.015,base-amplitude)
    amp.inputs['To Max'].default_value=min(.985,base+amplitude)
    bump=nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.32
    bump.inputs['Distance'].default_value=depth
    uv.location=(-1030,120)
    tex.location=(-807,120)
    amp.location=(-539,182)
    bump.location=(-521,-121)
    nt.links.new(uv.outputs['Object'],tex.inputs['Vector'])
    nt.links.new(tex.outputs['Fac'],amp.inputs['Value'])
    nt.links.new(tex.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(amp.outputs[0],bsdf.inputs['Roughness'])
    nt.links.new(bump.outputs[0],bsdf.inputs['Normal'])


def architecture(make):
    mats={}
    for key,(color,rough,metal) in FINISHES.items():
        m=make('V4_'+key,color,rough,metal)
        bs=m.node_tree.nodes['Principled BSDF']
        if key.startswith('ashlar') or key in ('stone','limestone','plinth','paving','road','tablet'):
            microfinish(m,145 if key!='road' else 67,.108,.00068 if key!='road' else .0023)
        if key in ('glazing','clerestory','water'):
            bs.inputs['Transmission Weight'].default_value={'water':.62,'glazing':.47,'clerestory':.32}[key]
            bs.inputs['IOR'].default_value=1.333 if key=='water' else 1.5
            bs.inputs['Coat Weight'].default_value=.31
            bs.inputs['Coat Roughness'].default_value=.075
        if key=='water': microfinish(m,3.71,.053,.014)
        mats[key]=m
    return mats


class PortableMaterials:
    """Switch only nonportable node inputs off for export. Restore the saved .blend graph."""
    def __init__(self,col):
        self.used={m for ob in col.objects for m in ob.data.materials}
        self.links=[]
        self.values=[]

    def __enter__(self):
        for m in self.used:
            nt=m.node_tree
            bs=nt.nodes['Principled BSDF']
            assert not bs.inputs['Base Color'].is_linked
            for slot in ('Roughness','Normal'):
                for link in list(bs.inputs[slot].links):
                    self.links.append((nt,link.from_socket,link.to_socket))
                    nt.links.remove(link)
            trans=bs.inputs['Transmission Weight']
            if trans.default_value:
                self.values.append((trans,trans.default_value))
                trans.default_value=0
            if m.name in ('V4_glazing','V4_clerestory'):
                alpha=bs.inputs['Alpha']
                self.values.append((alpha,alpha.default_value))
                alpha.default_value=.63 if m.name=='V4_glazing' else .76
                m.surface_render_method='BLENDED'

    def __exit__(self,*exc):
        for nt,a,b in self.links: nt.links.new(a,b)
        for slot,num in self.values: slot.default_value=num
