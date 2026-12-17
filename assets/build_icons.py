from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
root=Path(__file__).parent
def box(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
shapes={'play':[[(6,4),(20,12),(6,20)]],'split':[[(4,17),(17,4),(20,7),(7,20)],[(4,7),(7,4),(20,17),(17,20)]],
'audio':[box(3,9,2,6),box(8,4,2,16),box(13,7,2,10),box(18,3,2,18)],'export':[box(11,7,2,10),[(5,10),(12,3),(19,10)],box(4,17,2,5),box(18,17,2,5),box(4,20,16,2)]}
glyphs={'.notdef':TTGlyphPen(None).glyph()}
for name,polys in shapes.items():
 pen=TTGlyphPen(None)
 for poly in polys:
  pts=[(x*36,(24-y)*36) for x,y in poly]
  pen.moveTo(pts[0])
  for p in pts[1:]:pen.lineTo(p)
  pen.closePath()
 glyphs[name]=pen.glyph()
b=FontBuilder(1000,isTTF=True);b.setupGlyphOrder(list(glyphs));b.setupCharacterMap({0xE920+i:k for i,k in enumerate(shapes)});b.setupGlyf(glyphs);b.setupHorizontalMetrics({k:(936,0) for k in glyphs});b.setupHorizontalHeader(ascent=900,descent=-100);b.setupNameTable({'familyName':'Rakurs Symbols','styleName':'Regular','uniqueFontIdentifier':'RakursSymbols-Regular','fullName':'Rakurs Symbols','psName':'RakursSymbols-Regular'});b.setupOS2(sTypoAscender=900,sTypoDescender=-100,usWinAscent=900,usWinDescent=100);b.setupPost();b.setupMaxp();b.save(root/'Rakurs-Symbols.ttf')
