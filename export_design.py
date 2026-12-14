from asset_format import svg_icon
import prototype_actions as proto
import element_behaviour as behaviour
import wireframe_handoff as wire
from google_assets import template_symbols, font_variant, font_css_url
from vector_geometry import read_vector, is_polygon, polygon_css, svg_path
import html
import math
import json
import re
from pathlib import Path
from PySide6.QtCore import QObject, QUrl, Slot


def _template_svg(name, color='#334155', stroke=2):
    source=template_symbols().get(name,'')
    return svg_icon(source,color,stroke) if source else ''


class DesignExporter(QObject):
    @Slot(str, QUrl, result=str)
    def saveProject(self, data, destination):
        try:
            Path(destination.toLocalFile()).write_text(data, encoding='utf-8')
            return ''
        except OSError as exc:
            return str(exc)

    @Slot(QUrl, result=str)
    def openProject(self, source):
        try:
            data = json.loads(Path(source.toLocalFile()).read_text(encoding='utf-8'))
            if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('nodes'), list):
                raise ValueError('Not a supported project file')
            if data.get('mode') not in ('Web app', 'Mobile app') or not isinstance(data.get('name'), str):
                raise ValueError('Invalid project metadata')
            if 'pages' in data:
                pages=data['pages']
                if not isinstance(pages,list) or not pages or any(
                    not isinstance(p,dict) or not isinstance(p.get('id'),str) or not p['id']
                    or not isinstance(p.get('name'),str) or not isinstance(p.get('nodes'),list)
                    for p in pages
                ) or len({p['id'] for p in pages})!=len(pages):
                    raise ValueError('Invalid page collection')
            return json.dumps(data)
        except (OSError, ValueError) as exc:
            return json.dumps({'error': str(exc)})

    @Slot(str, str, QUrl, result=str)
    def saveHandoff(self, title, data, destination):
        try:
            Path(destination.toLocalFile()).write_text(wire.report(title,json.loads(data)),encoding='utf-8')
            return 'Developer handoff exported'
        except (OSError,ValueError,TypeError) as exc:
            return f'Handoff export failed: {exc}'

    @Slot(str, str, QUrl, result=str)
    def save(self, title, data, destination):
        try:
            Path(destination.toLocalFile()).write_text(render(title, json.loads(data)), encoding='utf-8')
            return 'HTML + CSS exported'
        except (OSError, ValueError) as exc:
            return f'Export failed: {exc}'


def visual_transform(obj, width, height):
    fx,fy=(-1 if obj.get(k) else 1 for k in ('flipX','flipY'))
    kx,ky=(float(obj.get(k,0)) for k in ('skew','skewY'))
    bw,bh=float(obj.get('sw',0))*width,float(obj.get('sh',0))*height
    # Match Qt: rotation around the center, skew from the local origin,
    # then reflection about the object's center.
    tx=50*fx*math.tan(math.radians(kx))*bh/bw if bw else 0
    ty=50*fy*math.tan(math.radians(ky))*bw/bh if bh else 0
    return f'translate({tx:.8f}%,{ty:.8f}%) scale({fx},{fy}) skew({kx}deg,{ky}deg) rotate({float(obj.get("angle",0))}deg)'


def curved_text_svg(obj, width, height, path_id):
    box_w=max(1,float(obj.get('sw',0))*width)
    box_h=max(1,float(obj.get('sh',0))*height)
    pad=max(0,float(obj.get('padding',0)))
    inset=max(0,float(obj.get('iconInset',0)))
    x0=pad if obj.get('iconSide')!='start' else inset
    x1=max(x0+1,box_w-(inset if obj.get('iconSide')=='end' else pad))
    font=max(1,float(obj.get('fontSize',16)))
    line_height=font*float(obj.get('leading',100))/100*1.15
    lines=obj.get('caption','').split('\n')
    baseline=pad+font*.92
    if obj.get('templateNode'):
        baseline=max(baseline,(box_h-line_height*len(lines))/2+font*.92)
    bend=float(obj.get('textCurve',0))
    family=re.sub(r'[^a-zA-Z0-9 ,_-]', '',obj.get('family','sans-serif')) or 'sans-serif'
    alignment={'Center':0.5,'Right':1}.get(obj.get('alignment'),0)
    tint=obj.get('tint','#000000');outline=obj.get('outline','#000000')
    tint=tint if re.fullmatch(r'#[0-9a-fA-F]{6}',tint) else '#000000'
    outline=outline if re.fullmatch(r'#[0-9a-fA-F]{6}',outline) else '#000000'
    stroke=max(0,float(obj.get('textStroke',0)))
    path_defs=[];content=[]
    for i,line in enumerate(lines):
        y=baseline+line_height*i
        key=f'{path_id}-{i}'
        path_defs.append(f'<path id="{key}" d="M{x0:.3f} {y:.3f} Q{(x0+x1)/2:.3f} {y+2*bend:.3f} {x1:.3f} {y:.3f}"/>')
        content.append(f'<text text-anchor="middle" xml:space="preserve"><textPath href="#{key}" startOffset="50%">{html.escape(line)}</textPath></text>')
    label=html.escape(obj.get('caption',''),quote=True)
    return (f'<svg class="curved-live-text" data-curve="{x0},{x1},{baseline},{line_height},{bend},{alignment}" viewBox="0 0 {box_w:.3f} {box_h:.3f}" role="img" aria-label="{label}" '
            f'style="width:100%;height:100%;overflow:visible;fill:{tint};stroke:{outline};stroke-width:{stroke};paint-order:stroke fill;'
            f'letter-spacing:{float(obj.get("textTracking",0))}px;font-family:{family};font-size:{font}px;font-weight:{float(obj.get("weight",400))};font-style:{"italic" if obj.get("italic") else "normal"}">'
            + '<defs>'+''.join(path_defs)+'</defs>'+''.join(content)+'</svg>')


def _script_json(value):
    return json.dumps(value,ensure_ascii=True).replace('<',r'\u003c')


def render(title, design):
    pages=design.get('pages') or []
    if not pages:
        return _render_page(title,design)
    documents={p['id']:{'name':p['name'],'html':_render_page(title,dict(design,
        items=p['nodes'],height=p.get('height') or 0,viewport=p.get('width') or 0,
        pageId=p['id'],inPageHost=len(pages)>1))} for p in pages}
    if len(documents)==1:
        return next(iter(documents.values()))['html']
    data=_script_json(documents)
    first=_script_json(pages[0]['id'])
    return f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title>
<style>html,body{{margin:0;width:100%;height:100%;overflow:hidden}}iframe{{display:block;width:100%;height:100%;border:0}}</style>
<iframe sandbox="allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox" allow="gamepad" title="Page"></iframe>
<script>
(() => {{
  const pages={data}, frame=document.querySelector('iframe');
  let active='', pending='', transition=null, busy=false, values=[], player='', previous=[];
  const trail=[];
  const reduced=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
  const offset=(d,sign)=>{{const n=sign*100+'%';return d.direction==='up'||d.direction==='down'?'0 '+n:n+' 0';}};
  function animate(d,out) {{
    if(!d || reduced() || ['instant','smart'].includes(d.transition)||!d.duration)return Promise.resolve();
    const directional=['move-in','move-out','push','slide-in','slide-out'].includes(d.transition);
    if(out&&['move-in','slide-in'].includes(d.transition))return Promise.resolve();
    if(!out&&['move-out','slide-out'].includes(d.transition))return Promise.resolve();
    const sign=['left','up'].includes(d.direction)?1:-1;
    const displaced=directional?{{translate:offset(d,out?-sign:sign),opacity:d.transition.startsWith('slide')?.65:1}}:d.transition==='scale'?{{opacity:0,scale:.96}}:{{opacity:0}};
    const normal={{translate:'0 0',opacity:1}};
    return frame.animate(out?[normal,displaced]:[displaced,normal],{{duration:d.duration,easing:'ease-out'}}).finished.catch(()=>{{}});
  }}
  async function show(page, anchor, d, remember=true, match=[]) {{
    if (busy || !Object.prototype.hasOwnProperty.call(pages,page)) return;
    if (page===active) {{
      frame.contentWindow.postMessage({{kind:'panel-arrive',page,anchor,values}},'*');
      return;
    }}
    busy=true;
    if(active){{if(remember)trail.push(active);await animate(d,true);}}
    active=page; pending=anchor; transition=d; previous=match; frame.title=pages[page].name;
    frame.srcdoc=pages[page].html;
  }}
  setInterval(()=>{{
    if(busy||!active||player!==active)return;
    let pads=[];try{{pads=navigator.getGamepads?.()||[];}}catch{{}}
    const buttons=Array.from(pads).flatMap(p=>p?Array.from(p.buttons).flatMap((b,i)=>b.pressed?[i]:[]):[]);
    frame.contentWindow.postMessage({{kind:'panel-buttons',page:active,buttons}},'*');
  }},60);
  window.addEventListener('message',event=>{{
    if(event.source!==frame.contentWindow || !event.data) return;
    const msg=event.data;
    if(msg.kind==='panel-ready' && msg.page===active) {{
      frame.contentWindow.postMessage({{kind:'panel-arrive',page:active,anchor:pending,values,transition,match:previous}},'*');
      pending='';const d=transition, readyPage=active;transition=null;busy=false;
      animate(d,false).finally(()=>{{
        if(readyPage===active&&!busy)frame.contentWindow.postMessage({{kind:'panel-start',page:readyPage}},'*');
      }});
    }} else if(msg.kind==='panel-external' && msg.from===active) {{
      try {{const u=new URL(msg.url);if(u.protocol==='http:'||u.protocol==='https:')window.location.assign(u.href);}}catch{{}}
    }} else if(msg.kind==='panel-player' && msg.from===active) {{player=active;
    }} else if(!busy && msg.from===active && (msg.kind==='panel-nav'||msg.kind==='panel-back')) {{
      if(Array.isArray(msg.values))values=msg.values.slice(0,100);
      const d=msg.transition, match=Array.isArray(msg.match)?msg.match.slice(0,180):[];
      if(msg.kind==='panel-back'&&trail.length)show(trail.pop(),'',d,false,match);
      if(msg.kind==='panel-nav'&&typeof msg.page==='string'&&typeof msg.anchor==='string')show(msg.page,msg.anchor,d,true,match);
    }}
  }});
  show({first},'');
}})();
</script></html>'''


def _render_page(title, design):
    exact = design.get('placement') == 'canvas'
    mobile = design['mobile']
    default_width=390 if mobile else 1440
    preset=design.get('viewport')
    width=preset if type(preset) is int and preset in (375,390,768,1440) else default_width
    fold={375:812,390:844,768:1024,1440:810}[width]
    height = max(fold, min(4000, int(design.get('height', fold))))
    design_sections = {o.get('uid'): o.get('parentUid') for o in design['items'] if o['kind'] == 'Design Section' and o.get('uid')}
    items = []
    for obj in design['items']:
        if obj['kind'] in ('Design Section','Group'): continue
        obj = dict(obj)
        if exact and obj.get('uiType')=='nav-logo' and obj.get('family')=='Georgia, serif':
            obj['family']='sans-serif'
        parent = obj.get('parentUid'); seen = set()
        while parent in design_sections and parent not in seen:
            seen.add(parent); parent = design_sections[parent]
        obj['parentUid'] = parent
        items.append(obj)
    frames = {o.get('uid') for o in items if o['kind'] == 'Frame' and o.get('uid')}
    if not exact and not any(o.get('parentUid') for o in items):
        items = sorted(items, key=lambda o: (o['sy'],o['sx']))
    has_main = any(o.get("templateNode") and o.get("semantic")=="main" and not o.get("hidden") for o in items)
    emitted_main = False
    text_paths = 0
    overlay_ids = {o.get("uid"): f"editorial-menu-{i}" for i,o in enumerate(items) if o.get("uiType")=="editorial-overlay"}
    def subnav_slug(value):
        return re.sub(r'[^a-z0-9]+','-',str(value or '').lower()).strip('-')
    subnav_slugs = {subnav_slug(o.get('caption')) for o in items if o.get('uiType')=='sticky-tab' and not o.get('hidden')} - {''}
    subnav_targets = {}
    for candidate in sorted(items,key=lambda o:o.get('sy',0)):
        if candidate.get('hidden') or candidate.get('uiType')=='sticky-tab': continue
        if candidate.get('kind') not in ('Frame','Text'): continue
        slug = subnav_slug(candidate.get('label') if candidate['kind']=='Frame' else candidate.get('caption'))
        if slug in subnav_slugs and slug not in subnav_targets: subnav_targets[slug]=candidate
    subnav_ids = {id(o):'section-'+slug for slug,o in subnav_targets.items()}
    has_toc = any(o.get('uiType')=='toc-rail' and not o.get('hidden') for o in items)
    toc_headings = sorted((o for o in items if has_toc and o['kind']=='Text' and o.get('semantic') in ('h2','h3') and o.get('caption','').strip() and not o.get('hidden') and not o.get('uiType')),key=lambda o:(o.get('sy',0),o.get('sx',0)))
    toc_ids = {id(o):subnav_ids.get(id(o),f'toc-heading-{i+1}') for i,o in enumerate(toc_headings)}
    def color_value(value,fallback):
        return value if isinstance(value,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',value) else fallback

    text_uids = {o.get('uid') for o in items if o['kind']=='Text' and o.get('uid')}
    companion_layers = {}
    for o in items:
        if o.get('companionUid') in text_uids and o.get('uiType') in ('template-background','template-icon'):
            companion_layers.setdefault(o['companionUid'], {})[o['uiType']] = o
    page_id=str(design.get('pageId','page-1'))
    in_page_host=bool(design.get('inPageHost'))
    has_handoff=any(wire.spec(o) or proto.event_data(o).get('targetType')=='toast' for o in items)
    handoff_css=wire.CSS if has_handoff else ''
    handoff_script='<script>'+wire.RUNTIME+'</script>' if has_handoff else ''
    has_behaviour=any(behaviour.settings(o) or proto.event_data(o).get('targetType')=='state' for o in items)
    behaviour_css=behaviour.CSS if has_behaviour else ''
    behaviour_script=('<script>'+behaviour.RUNTIME.replace('DESIGN_WIDTH',str(width)).replace('DESIGN_HEIGHT',str(fold))+'</script>') if has_behaviour else ''
    viewport_attr=f' data-design-viewport="{fold}"' if exact and has_behaviour else ''
    def navigation_attrs(obj,tag):
        uid=str(obj.get('uid',''))
        attrs=f' data-anchor-id="{html.escape(page_id+"/"+uid,quote=True)}"' if uid else ''
        if obj.get('label'):
            attrs+=f' data-label="{html.escape(str(obj["label"]),quote=True)}"'
        parent_uid=obj.get('companionUid') or obj.get('parentUid')
        if parent_uid:attrs+=f' data-parent-id="{html.escape(page_id+"/"+str(parent_uid),quote=True)}"'
        attrs+=behaviour.attributes(obj,width,height,has_behaviour or has_handoff)
        if has_handoff:
            attrs+=wire.attrs(obj)
            if obj.get('semantic')=='main':attrs+=' data-main-content'
        event=proto.event_data(obj)
        if not event:return attrs
        attrs+=proto.attributes(obj)
        if tag not in ('a','button','summary'):attrs+=' tabindex="0" role="link"'
        if obj.get('kind')!='Text' and obj.get('label') and obj.get('semantic')!='nav':
            attrs+=f' aria-label="{html.escape(str(obj["label"]),quote=True)}"'
        return attrs

    def emit(obj, ancestors, parent_tag=""):
        nonlocal emitted_main,text_paths
        if not exact and obj.get('companionUid') in text_uids and obj.get('uiType') in ('template-background','template-icon'):
            return ''
        layers = {} if exact else companion_layers.get(obj.get('uid'), {})
        background = layers.get('template-background')
        icon_layer = layers.get('template-icon')
        kind = obj['kind'].lower()
        def color(key, fallback):
            value = obj.get(key, '')
            return value if re.fullmatch(r'#[0-9a-fA-F]{6}', value) else fallback
        def number(key, default=0):
            return float(obj.get(key, default))
        tint = color('tint', '#6554db')
        secondary = color('secondary', '#20b7a0')
        style = ';'.join(f'--{key}:{number(key):.8f}' for key in ('sx', 'sy', 'sw', 'sh'))
        style += f';--ink:{tint};--pad:calc({int(obj["padding"]) // 4} * var(--space-unit))'
        fill = {'None': 'transparent', 'Linear': f'linear-gradient({number("direction",90)}deg,{tint},{secondary})', 'Radial': f'radial-gradient({tint},{secondary})'}.get(obj.get('fill'), tint)
        style += f';--fill:{fill};border-radius:{number("corner")}px;--base:{visual_transform(obj,width,height)};transform:var(--base)'
        sector = kind=='ellipse' and obj.get('ellipseMode') in ('Arc','Pie')
        if kind == 'ellipse' and not sector: style += ';border-radius:50%'
        caption_svg = ''
        if kind in ('polygon','star'):
            sides = max(3,min(24,int(number('sides',5))))
            count = sides * (2 if kind == 'star' else 1)
            points = ','.join(f'{50+r*math.sin(i*math.tau/count):.3f}% {50-r*math.cos(i*math.tau/count):.3f}%' for i in range(count) for r in [22.5 if kind == 'star' and i%2 else 50])
            if number('stroke'):
                svg_points = points.replace('%','')
                paint = 'none' if obj.get('fill') == 'None' else tint
                caption_svg = f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><polygon points="{svg_points}" fill="{paint}" stroke="{color("outline", "#000000")}" stroke-width="{number("stroke")}" vector-effect="non-scaling-stroke"/></svg>'
                style += ';background:transparent'
            else:
                style += f';clip-path:polygon({points})'
        elif any(number(k) for k in ('clipT','clipR','clipB','clipL')):
            style += ';clip-path:inset(' + ' '.join(f'{100*number(k):.5f}%' for k in ('clipT','clipR','clipB','clipL')) + ')'
        elif number('crop'): style += f';clip-path:inset({number("crop")}%)' 
        if number('stroke') and kind not in ('icon','path','curve','polygon','star'): style += f';border:{number("stroke")}px solid {color("outline", "#202637")}'
        if number('shadow'): style += f';box-shadow:0 {number("shadow")}px {number("shadow")}px #0004'
        if kind == 'text':
            family = re.sub(r'[^a-zA-Z0-9 ,_-]', '', obj.get('family','sans-serif')) or 'sans-serif'
            style += f';font-family:{family};font-size:{number("fontSize",16)}px;font-weight:{number("weight",400)};line-height:{number("leading",120)/100};text-align:{obj.get("alignment","Left").lower() if obj.get("alignment") in ("Left","Right","Center") else "left"}'
        if kind=='text':
            if obj.get('italic'): style+=';font-style:italic'
            if number('textTracking'): style+=f';letter-spacing:{number("textTracking")}px'
            if obj.get('autoText'): style+=';white-space:pre;overflow-wrap:normal'
            elif obj.get('paragraphText'): style+=';white-space:pre-wrap;overflow:hidden'
        if kind=='text' and number('textStroke')>0:
            style += f';-webkit-text-stroke:{number("textStroke")}px {color("outline","#000000")};paint-order:stroke fill'
        if number('duration') > 0:
            style += f';--end:translate({number("motionX")}px,{number("motionY")}px) rotate({number("motionAngle")}deg) scale({number("motionScale",100)/100});--end-opacity:{number("motionOpacity",100)/100};animation:object-motion {number("duration")}ms ease both'
        caption = html.escape(obj['caption']) if kind == 'text' else caption_svg
        if kind=='text' and number('textCurve') and obj.get('semantic') not in ('input','table'):
            text_paths += 1
            caption=curved_text_svg(obj,width,height,f'live-curve-{text_paths}')
        preset=obj.get('motionPreset')
        if preset in ('fade','slide','pulse'):
            style += f';animation:preset-{preset} {max(50,number("duration",600))}ms ease both'
        if kind == 'icon':
            try: caption = svg_icon(obj.get('assetSvg',''),tint,number('stroke',2))
            except (ValueError,SyntaxError): caption = ''
            name=html.escape(re.sub(r'[^a-z0-9_-]','',obj.get('assetName','')))
            provider='Google Material Symbol' if obj.get('assetProvider')=='google-material' else 'Saved SVG icon'
            caption=f'<!-- {provider}: {name} -->'+caption
        if kind == 'path':
            vector = read_vector(obj)
            simple = is_polygon(vector) and not number('stroke') and not any(number(k) for k in ('crop','clipT','clipR','clipB','clipL'))
            if simple:
                style += f';clip-path:{polygon_css(vector)};background:var(--fill)'
            elif vector['nodes']:
                closed = vector['closed']
                tint_svg = tint if closed and obj.get('fill') != 'None' else 'none'
                stroke = color('outline','#202637') if number('stroke') else tint
                caption = f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="{svg_path(vector)}" fill="{tint_svg}" stroke="{stroke}" stroke-width="{number("stroke")}" vector-effect="non-scaling-stroke"/></svg>'
        if sector:
            start=number('arcStart')
            sweep=max(-359.99,min(359.99,number('arcSweep',90)))
            a,b=math.radians(start),math.radians(start+sweep)
            x,y=50+50*math.cos(a),50+50*math.sin(a)
            tx,ty=50+50*math.cos(b),50+50*math.sin(b)
            path=f'M{x:.6f} {y:.6f} A50 50 0 {int(abs(sweep)>180)} {int(sweep>0)} {tx:.6f} {ty:.6f}'
            pie=obj.get('ellipseMode')=='Pie'
            if pie: path+=' L50 50 Z'
            paint=tint if pie and obj.get('fill')!='None' else 'none'
            outline=color('outline','#000000') if number('stroke') else 'none'
            style+=';background:transparent;border:0;border-radius:0'
            caption=f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" style="width:100%;height:100%;overflow:visible"><path d="{path}" fill="{paint}" stroke="{outline}" stroke-width="{number("stroke")}" vector-effect="non-scaling-stroke"/></svg>'
        if kind == 'curve':
            c = min(100,max(0,number('curve',50)))
            caption = f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="M0 100 C{c} 0 {100-c} 0 100 100 Z" fill="none" stroke="{color("outline", "#000000")}" stroke-width="{number("stroke")}" /></svg>'
        tag = 'section' if kind == 'section' else 'div'
        uid = obj.get('uid')
        if obj.get('hidden') or (exact and obj.get('canvasHidden')) or (uid and uid in ancestors):
            return ''
        semantic = obj.get('semantic')
        attrs = ''
        is_template = bool(obj.get('templateNode'))
        if kind == 'text' and semantic in ('h1','h2','h3','p','span','button','summary','a'):
            tag = 'li' if parent_tag == 'ul' and obj.get('uiType')!='dropdown-item' else semantic
            if tag == 'button': attrs = ' type="button"'
            elif tag == 'a':
                attrs = ' href="#"' 
                if obj.get('uiType') == 'nav-logo': attrs += ' aria-label="'+html.escape(obj.get('caption','Brand'),quote=True)+' home"' 
        if is_template and kind=='text':
            ui_fill = color('uiFill','')
            if background is not None:
                ui_fill = '' if background.get('hidden') or background.get('fill')=='None' else background.get('tint','')
                if not re.fullmatch(r'#[0-9a-fA-F]{6}',ui_fill): ui_fill=''
                if not background.get('hidden'):
                    stroke_color = background.get('outline','#64748b')
                    if not re.fullmatch(r'#[0-9a-fA-F]{6}',stroke_color): stroke_color='#64748b'
                    style += f';border-radius:{float(background.get("corner",0))}px;border:{float(background.get("stroke",0))}px solid {stroke_color}'
            if ui_fill: style += f';--ui-fill:{ui_fill}'
            if semantic=='input':
                tag='div'
                label=html.escape(obj.get('uiLabel','Control'),quote=True)
                typ=obj.get('uiType','text')
                if typ=='textarea': caption=f'<textarea aria-label="{label}" placeholder="Write a message…"></textarea>'
                elif typ=='select': caption=f'<select aria-label="{label}"><option>Choose an option</option><option>Option A</option><option>Option B</option></select>'
                else:
                    placeholder=f' placeholder="{html.escape(obj.get("caption", ""),quote=True)}"' if typ=='search' else ''
                    allowed={'email','text','checkbox','radio','range','date','file','search'}
                    role=' role="switch"' if typ=='switch' else ''
                    typ='checkbox' if typ=='switch' else typ if typ in allowed else 'text'
                    caption=f'<input type="{typ}" aria-label="{label}"{role}{placeholder}>'
            elif semantic=='table':
                tag='div'
                caption='<table><caption>Example orders</caption><thead><tr><th scope="col">Order</th><th scope="col">Customer</th><th scope="col">Status</th></tr></thead><tbody><tr><td>#1042</td><td>Avery</td><td>Paid</td></tr><tr><td>#1041</td><td>Sam</td><td>Pending</td></tr><tr><td>#1040</td><td>Morgan</td><td>Paid</td></tr></tbody></table>'

        media=proto.video(obj)
        field=wire.field_markup(obj,page_id)
        if media or field:
            tag='div';attrs='';caption=field or media
        if exact:
            # Canvas coordinates are page-global, including children and companion layers.
            # Keep the original list order for overlap/stacking and omit layout-only wrappers.
            style += ';'+';'.join(f'{prop}:{number(key)*scale:.8f}px' for prop,key,scale in
                                  (('left','sx',width),('top','sy',height),('width','sw',width),('height','sh',height)))
            if kind=='text':
                ui = str(obj.get('uiType',''))
                pad=1 if ui.startswith('kit-') else 8 if obj.get('uiFill') else number('padding')
                left=number('iconInset') if obj.get('iconSide')=='start' else pad
                right=number('iconInset') if obj.get('iconSide')=='end' else pad
                if number('textCurve') and semantic not in ('input','table'):left=right=pad=0
                style+=f';padding:{pad}px {right}px {pad}px {left}px;border:0'
                if obj.get('uiFill'):style+=';background:var(--ui-fill)'
                if obj.get('autoText') or number('textCurve'):style+=';overflow:visible'
                elif semantic not in ('input','table'):style+=';white-space:pre-wrap'
                if (obj.get('uiFill') or (is_template and ui)) and not number('textCurve') and semantic not in ('input','table'):
                    style+=';align-content:center'
            elif kind=='frame' and semantic in ('section','nav','article','aside','header','footer','form'):
                tag=semantic
            attrs+=f' data-layer="{html.escape(str(uid or ""),quote=True)}"'
            attrs+=navigation_attrs(obj,tag)
            return f'<{tag} class="object canvas-item {kind}" style="{html.escape(style,quote=True)}"{attrs}>{caption}</{tag}>'

        if kind == 'frame':
            tag = semantic if semantic in ('section','nav','article','aside','div','header','footer','main','form','details','ul','dialog') else 'div'
            if tag=='main':
                if emitted_main: tag='section'
                else: emitted_main=True;attrs=' id="main-content"'
            if tag=='nav': attrs=' aria-label="'+html.escape(obj.get('uiLabel') or 'Primary navigation',quote=True)+'"'
            elif tag=='dialog':
                if obj.get('uiType')=='offcanvas-drawer':
                    attrs=f' id="offcanvas-{next(i for i,o in enumerate(items) if o is obj)}" aria-label="{html.escape(obj.get("uiLabel") or "Workspace menu",quote=True)}"'
                elif obj.get('uiType')=='editorial-overlay':
                    attrs=f' id="{overlay_ids[uid]}" aria-label="Studio navigation"'
                else: attrs=' open aria-label="Example dialog"' 
            elif tag=='details' and obj.get('uiType')!='tree-branch-closed': attrs=' open'
            if semantic in ('alert','status'): attrs=f' role="{semantic}"'
            flow = {'Row':'row','Column':'column','Grid':'grid'}
            desktop = flow.get(obj.get('flow'), 'column')
            mobile_flow = flow.get(obj.get('mobileFlow'),desktop)
            for prefix, mode in [('desktop',desktop),('mobile',mobile_flow)]:
                style += f';--{prefix}-display:{"grid" if mode == "grid" else "flex"};--{prefix}-direction:{mode if mode != "grid" else "row"};--{prefix}-tracks:repeat({max(1,min(12,int(number("columns",3))))},minmax(0,1fr))'
            style += f';--gap:calc({max(0,int(number("gap",8))//4)} * var(--space-unit))'
            if uid:
                children = [child for child in items if child.get('parentUid') == uid]
                if obj.get('uiType') in ('dropdown-navbar','mega-navbar'):
                    content=[]
                    panel=''.join(emit(c, ancestors | {uid}, tag) for c in children if c.get('uiType') in ('dropdown-panel','mega-panel'))
                    for c in children:
                        role=c.get('uiType')
                        if role in ('dropdown-panel','mega-panel'): continue
                        markup=emit(c, ancestors | {uid}, tag)
                        if role in ('dropdown-trigger','mega-trigger') and markup: markup=f'<details class="nav-disclosure">{markup}{panel}</details>'
                        content.append(markup)
                    caption=''.join(content)
                elif obj.get('uiType')=='split-navbar':
                    def slot(roles):
                        return ''.join(emit(child, ancestors | {uid}, tag) for child in children if child.get('uiType') in roles)
                    caption = ('<div class="nav-start">'+slot({'nav-left'})+'</div>'
                               '<div class="nav-center">'+slot({'nav-logo'})+'</div>'
                               '<div class="nav-end">'+slot({'nav-right','nav-action'})+'</div>'
                               + slot({child.get('uiType') for child in children} - {'nav-left','nav-logo','nav-right','nav-action'}))
                else:
                    caption = ''.join(emit(child, ancestors | {uid}, tag) for child in children)
        classes = f'object {kind}' + (' template-node' if is_template else '')
        role = obj.get('uiType')
        if tag=='button' and role in ('kit-filled','kit-outline','kit-tonal','kit-ghost','kit-text','kit-elevated','kit-danger','kit-toggle','kit-disabled','kit-busy'):
            classes += ' kit-button '+role
            style += f';--kit-height:{max(24,number("sh")*height):.3f}px;--kit-width:{max(24,number("sw")*width):.3f}px'
            if obj.get('uiLabel'): attrs += ' aria-label="'+html.escape(obj['uiLabel'],quote=True)+'"'
            if role=='kit-toggle': attrs += ' aria-pressed="false"'
            if role in ('kit-disabled','kit-busy'): attrs += ' disabled'
            if role=='kit-busy': attrs += ' aria-busy="true"'
        if role in ('offcanvas-shell','offcanvas-trigger','offcanvas-drawer','offcanvas-brand','offcanvas-close','offcanvas-links','offcanvas-current','offcanvas-link'): classes += ' '+role
        if role=='offcanvas-trigger' and tag=='button': attrs += ' aria-haspopup="dialog" aria-expanded="false"'
        if role=='offcanvas-close' and tag=='button': attrs += ' aria-label="Close menu" autofocus'
        if role=='offcanvas-current' and tag=='a': attrs += ' aria-current="page"'
        if role in ('toc-rail','toc-title','toc-links','toc-active','toc-sub','toc-link'): classes += ' '+role
        if role in ('toc-guide','toc-marker','toc-title'): return ''
        if role=='toc-rail' and tag=='aside':
            title=next((o.get('caption') for o in items if o.get('parentUid')==uid and o.get('uiType')=='toc-title' and not o.get('hidden')),None) or 'On this page'
            attrs += f' aria-label="{html.escape(title,quote=True)}"'
            caption=f'<details class="toc-disclosure" open><summary>{html.escape(title)}</summary>{caption}</details>'
        if role=='toc-links' and toc_headings:
            caption=''.join(f'<a class="toc-link{" toc-sub" if h.get("semantic")=="h3" else ""}" href="#{toc_ids[id(h)]}">{html.escape(h["caption"])}</a>' for h in toc_headings)
        if role in ('toc-active','toc-sub','toc-link') and tag=='a':
            slug=subnav_slug(obj.get('caption'))
            attrs=f' href="#section-{slug}"'
        if id(obj) in toc_ids and id(obj) not in subnav_ids:
            attrs += f' id="{toc_ids[id(obj)]}" data-toc-target'
        if role in ('facet-sidebar','facet-heading','facet-clear','facet-group','facet-summary','facet-min','facet-max','facet-range','facet-brand','facet-extra','facet-swatch','facet-stock'): classes += ' '+role
        if role=='facet-sidebar' and tag=='aside':
            attrs += ' aria-label="Catalog filters"'
            caption = '<div class="facet-chips" aria-label="Active filters" hidden></div>'+caption+'<output class="facet-status" role="status"></output>'
        if role=='facet-group':
            extra = re.findall(r'<label class="facet-brand-row facet-extra-row"[^>]*>.*?</label>',caption,re.S)
            if extra:
                for row in extra: caption=caption.replace(row,'',1)
                caption += '<details class="facet-more"><summary>Show more brands</summary>'+''.join(extra)+'</details>'
        if role in ('facet-min','facet-max'):
            name = 'min' if role=='facet-min' else 'max'
            val = 0 if name=='min' else 500
            caption = f'<label><span>{"Min" if name=="min" else "Max"} ($)</span><input type="number" data-price="{name}" min="0" max="500" value="{val}"></label>'
        if role=='facet-range':
            tag='div'
            caption = ('<label>Minimum price slider<input type="range" data-price="min" min="0" max="500" value="0"></label>'
                       '<label>Maximum price slider<input type="range" data-price="max" min="0" max="500" value="500"></label>')
        if role in ('facet-brand','facet-extra'):
            value=html.escape(obj['caption'],quote=True)
            count=html.escape(obj.get('uiLabel',''))
            extra_class=' facet-extra-row' if role=='facet-extra' else ''
            return f'<label class="facet-brand-row{extra_class}"><input type="checkbox" data-facet="brand" value="{value}"><span>{caption}</span><span class="facet-count">{count}</span></label>'
        if role=='facet-stock':
            return f'<label class="facet-brand-row"><input type="checkbox" role="switch" data-facet="stock"><span>{caption}</span></label>'
        if role=='facet-swatch' and tag=='button':
            attrs += f' data-facet="color" value="{html.escape(obj["caption"],quote=True)}" aria-pressed="false" aria-label="{html.escape(obj["caption"],quote=True)}"'
            caption = ''
        if role in ('drill-sidebar','drill-panel','drill-title','drill-link','drill-next','drill-back'): classes += ' '+role
        if role=='drill-sidebar' and tag=='aside':
            attrs += ' aria-label="Settings sidebar"'
            caption = f'<div class="drill-track">{caption}</div>'
        if role=='drill-panel':
            key=html.escape(obj.get('uiLabel',''),quote=True)
            attrs=f' data-drill-panel="{key}" aria-label="{key.capitalize()} navigation"'
            if key!='settings': attrs += ' inert aria-hidden="true"'
        if role in ('drill-next','drill-back') and tag=='button':
            attrs += f' data-drill-target="{html.escape(obj.get("uiLabel",""),quote=True)}"'
        if role=='drill-title': attrs += ' tabindex="-1"'
        if role in ('dual-shell','dual-primary','dual-module','dual-avatar','dual-secondary','dual-heading','dual-toggle','dual-links','dual-group','dual-current','dual-link'): classes += ' '+role
        if role=='dual-shell' and tag=='aside': attrs += ' aria-label="Workspace panels"'
        if role=='dual-module' and tag=='button':
            module=obj.get('uiLabel','Module')
            attrs += f' aria-label="{html.escape(module,quote=True)}" aria-pressed="{str(module=="Home").lower()}" title="{html.escape(module,quote=True)}"'
        if role=='dual-toggle' and tag=='button': attrs += ' aria-label="Collapse contextual panel" aria-expanded="true"'
        if role=='dual-current' and tag=='a': attrs += ' aria-current="page"'
        if role=='dual-primary': caption += '<button class="dual-reopen" type="button" aria-label="Expand contextual panel" aria-expanded="false">'+_template_svg('chevron-right','#ffffff')+'</button>'
        if role=='dual-secondary': attrs += f' id="dual-panel-{next(i for i,o in enumerate(items) if o is obj)}"'
        if role=='dual-heading': attrs += ' aria-live="polite"'
        if role=='tree-guide': return ''
        if role in ('tree-sidebar','tree-nav','tree-title','tree-link','tree-active','tree-branch','tree-branch-closed','tree-folder','tree-children'): classes += ' '+role
        if role=='tree-sidebar' and tag=='aside': attrs += ' aria-label="Documentation sidebar"'
        if role=='tree-active' and tag=='a': attrs += ' aria-current="page"'
        if role in ('hover-rail','hover-header','hover-brand','hover-nav','hover-active','hover-link','hover-pin'): classes += ' '+role
        if role=='hover-rail' and tag=='aside': attrs += ' aria-label="Pulse Cloud sidebar"'
        if role=='hover-active' and tag=='a': attrs += ' aria-current="page"'
        if role=='hover-pin' and tag=='button': attrs += ' aria-label="Pin sidebar open" aria-pressed="false" title="Pin sidebar open"'
        if role in ('hover-brand','hover-active','hover-link','hover-pin') and obj.get('uiLabel') and not obj.get('iconSide'):
            caption = '<span class="hover-icon" aria-hidden="true">'+html.escape(obj['uiLabel'])+'</span><span class="hover-label">'+caption+'</span>'
        if role in ('inset-sidebar','inset-brand','inset-nav','inset-active','inset-link','inset-user'): classes += ' '+role
        if role=='inset-sidebar' and tag=='aside': attrs += ' aria-label="Nova AI sidebar"'
        if role=='inset-active' and tag=='a': attrs += ' aria-current="page"'
        if role in ('inset-brand','inset-link','inset-active','inset-user') and obj.get('uiLabel') and not obj.get('iconSide'):
            caption = '<span class="inset-icon" aria-hidden="true">'+html.escape(obj['uiLabel'])+'</span><span>'+caption+'</span>'
        if role in ('mini-sidebar','mini-header','mini-brand','mini-toggle','mini-nav','mini-link','mini-active'): classes += ' '+role
        if role=='mini-sidebar' and tag=='aside': attrs += ' aria-label="Acme sidebar"'
        if role=='mini-nav' and uid:
            attrs += f' id="mini-nav-{next(i for i,o in enumerate(items) if o is obj)}"'
        if role=='mini-toggle' and tag=='button': attrs += ' aria-label="Collapse sidebar" aria-expanded="true"'
        if role in ('mini-link','mini-active') and tag=='a':
            attrs += ' data-tooltip="'+html.escape(obj['caption'],quote=True)+'"'
            if role=='mini-active': attrs += ' aria-current="page"'
        if role in ('mini-brand','mini-link','mini-active') and obj.get('uiLabel') and not obj.get('iconSide'):
            caption = '<span class="mini-icon" aria-hidden="true">'+html.escape(obj['uiLabel'])+'</span><span class="mini-label">'+caption+'</span>'
        if role in ('dock-sidebar','dock-brand','dock-nav','dock-group','dock-link','dock-active','dock-footer','dock-user'): classes += ' '+role
        if role=='dock-sidebar' and tag=='aside': attrs += ' aria-label="'+html.escape(obj.get('uiLabel') or 'Workspace sidebar',quote=True)+'"'
        if role=='dock-active' and tag=='a': attrs += ' aria-current="page"'
        if role in ('dock-brand','dock-link','dock-active','dock-user') and obj.get('uiLabel') and not obj.get('iconSide'):
            caption = '<span class="dock-icon" aria-hidden="true">'+html.escape(obj['uiLabel'])+'</span><span>'+caption+'</span>'
        if role in ('sidebar-template','sidebar-brand','sidebar-links','sidebar-group','sidebar-current','sidebar-link'): classes += ' '+role
        if role=='sidebar-template' and tag=='aside': attrs += ' aria-label="Workspace sidebar"'
        if role=='sidebar-current' and tag=='a': attrs += ' aria-current="page"'
        if role in ('sticky-subnav','sticky-tab','sticky-track','sticky-progress'): classes += ' '+role
        if role=='sticky-subnav':
            caption = '<div class="sticky-tab-row">'+caption+'</div><div class="sticky-progress-rail" aria-hidden="true"><div class="sticky-progress-fill"></div></div>'
        elif role in ('sticky-track','sticky-progress'):
            return ''
        elif role=='sticky-tab' and tag=='a':
            anchor = subnav_slug(obj.get('caption'))
            attrs = f' href="#section-{anchor}"'
        if id(obj) in subnav_ids:
            attrs += f' id="{subnav_ids[id(obj)]}" data-subnav-target'
        if role in ('workspace-topbar','workspace-toggle','workspace-crumbs','workspace-share','workspace-avatar','crumb-root','crumb-folder','crumb-current'): classes += ' '+role
        if tag=='span' and role=='crumb-current': attrs += ' aria-current="page"'
        if tag=='button' and role=='workspace-toggle': attrs += ' aria-label="Toggle workspace sidebar" aria-haspopup="dialog" aria-expanded="false"'
        if tag=='header' and role=='workspace-topbar':
            drawer_id = f'workspace-drawer-{next(i for i,o in enumerate(items) if o is obj)}'
            caption += (f'<dialog class="workspace-drawer" id="{drawer_id}" aria-label="Workspace sidebar">'
                        '<form method="dialog"><button autofocus aria-label="Close sidebar">'+_template_svg('x')+'</button></form>'
                        '<nav aria-label="Workspace"><a href="#workspace">Workspace</a><a href="#design-system">Design System</a></nav></dialog>'
                        '<output class="workspace-status" role="status"></output>')
        if role in ('command-navbar','command-brand','command-trigger','command-bell','command-avatar'): classes += ' '+role
        if tag=='button' and role=='command-trigger':
            attrs += ' aria-haspopup="dialog" aria-expanded="false" aria-keyshortcuts="Control+K Meta+K"'
            caption = '<span>'+caption+'</span><kbd aria-hidden="true">Ctrl K</kbd>'
        if tag=='header' and role=='command-navbar':
            palette_id = f'command-palette-{next(i for i,o in enumerate(items) if o is obj)}'
            caption += (f'<dialog class="command-palette" id="{palette_id}" aria-label="Command search">'
                '<div class="command-find"><input type="search" autofocus aria-label="Search commands" placeholder="Type a command…">'
                '<form method="dialog"><button aria-label="Close command search">Esc</button></form></div>'
                '<div class="command-results"><section><h2>Pages</h2><a href="#docs">Documentation</a><a href="#projects">Projects</a></section>'
                '<section><h2>Recent</h2><a href="#design-system">Design system</a><a href="#launch-plan">Launch plan</a></section>'
                '<section><h2>Actions</h2><button type="button" data-command="theme">Switch palette theme</button></section></div>'
                '<p class="command-empty" role="status" hidden>No matching commands.</p></dialog>')
        if role in ('editorial-top','editorial-brand','editorial-trigger','editorial-overlay','editorial-close','editorial-grid','editorial-links','editorial-destination','editorial-meta','editorial-kicker','editorial-email','editorial-social'): classes += ' '+role
        if tag=='button' and role=='editorial-trigger':
            menu = next((overlay_ids[o['uid']] for o in items if o.get('parentUid')==obj.get('parentUid') and o.get('uid') in overlay_ids and not o.get('hidden')), '')
            if menu: attrs += f' aria-haspopup="dialog" aria-expanded="false" aria-controls="{menu}"'
        elif tag=='button' and role=='editorial-close':
            attrs += ' autofocus aria-label="Close menu"'
        elif tag=='a' and role=='editorial-email' and re.fullmatch(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}',obj['caption']):
            attrs = f' href="mailto:{html.escape(obj["caption"],quote=True)}"'
        if role in ('mega-navbar','mega-brand','mega-link','mega-trigger','mega-panel','mega-col','mega-featured','mega-heading','mega-item','mega-eyebrow','mega-description'): classes += ' '+role
        if role in ('dropdown-navbar','dropdown-brand','dropdown-link','dropdown-trigger','dropdown-panel','dropdown-item'): classes += ' '+role
        if role in ('trigger-bar','trigger-brand','trigger-button'): classes += ' '+role
        if tag=='button' and role=='trigger-button':
            attrs += ''' aria-haspopup="dialog" onclick="const menu=this.closest('.trigger-bar')?.querySelector('dialog');if(menu&&!menu.open) menu.showModal()"'''
            if not obj.get('iconSide'): caption += _template_svg('menu')
        if tag=='header' and role=='trigger-bar':
            caption += (
                '<dialog class="trigger-overlay" aria-label="Site menu">'
                '<form method="dialog"><button autofocus aria-label="Close menu">Close '+_template_svg('x','#f8fafc')+'</button></form>'
                '<nav aria-label="Main menu"><a href="#work">Work</a><a href="#studio">Studio</a>'
                '<a href="#journal">Journal</a><a href="#contact">Contact</a></nav></dialog>'
            )
        if tag=='button' and role=='promo-dismiss':
            attrs += ''' aria-label="Dismiss announcement" onclick="const header=this.closest('.promo-header');this.parentElement.hidden=true;header.classList.add('promo-dismissed');header.querySelector('.promo-brand')?.focus()"'''
        if role in ('promo-header','promo-strip','promo-copy','promo-link','promo-dismiss','promo-main','promo-brand','promo-nav','promo-cart'): classes += ' '+role
        if role in ('split-navbar','nav-logo','nav-left','nav-right','nav-action','floating-pill-nav','pill-brand','pill-link','pill-action','double-navbar','double-top','double-bottom','double-brand','double-link','double-overflow'): classes += ' '+role
        if icon_layer and not icon_layer.get('hidden'):
            try:
                svg=svg_icon(icon_layer.get('assetSvg',''),color_value(icon_layer.get('tint'),tint),float(icon_layer.get('stroke',2)))
            except (ValueError,SyntaxError,TypeError): svg=''
            if svg:
                side=obj.get('iconSide','start')
                width_px=max(1,float(icon_layer.get('sw',.0139))*width)
                height_px=max(1,float(icon_layer.get('sh',.025))*height)
                # The native control keeps its semantics, but separately edited
                # companion icons retain their own orientation within it.
                icon_style = f'--icon-width:{width_px:.3f}px;--icon-height:{height_px:.3f}px'
                if any(icon_layer.get(k) for k in ('angle','skew','skewY','flipX','flipY')):
                    icon_style += ';transform:'+visual_transform(icon_layer,width,height)
                ico=f'<span class="template-lucide" aria-hidden="true" style="{icon_style}">{svg}</span>' 
                classes += ' with-lucide'
                if role=='kit-busy': classes+=' lucide-busy'
                if role=='command-bell': attrs+=' role="img" aria-label="Notifications"'
                hide_label= ' fold-label' if role in ('mini-brand','mini-link','mini-active','hover-brand','hover-link','hover-active','hover-pin') else ''
                label=f'<span class="template-control-label{hide_label}">{caption}</span>' if caption else ''
                caption=label+ico if side=='end' else ico+label
        if media or field:tag='div';attrs='';caption=field or media
        attrs+=navigation_attrs(obj,tag)
        markup = f'<{tag} class="{html.escape(classes)}" style="{html.escape(style,quote=True)}"{attrs}>{caption}</{tag}>' 
        if role in ('crumb-root','crumb-folder'):
            separator='<span class="crumb-separator" aria-hidden="true">/</span>'
            if role=='crumb-folder':
                return f'<span class="crumb-piece crumb-middle">{markup}{separator}</span><details class="crumb-overflow"><summary aria-label="Show hidden breadcrumb">{_template_svg("ellipsis")}</summary>{markup}</details><span class="crumb-compact-separator crumb-separator" aria-hidden="true">/</span>'
            return f'<span class="crumb-piece">{markup}{separator}</span>'
        return f'<li>{markup}</li>' if role=='dropdown-item' and parent_tag=='ul' else markup
    roots = items if exact else [obj for obj in items if obj.get('parentUid') not in frames]
    if has_toc and not exact: roots.sort(key=lambda obj: obj.get('uiType')!='toc-rail')
    parts = [emit(obj, set()) for obj in roots]
    notice = ''
    if any(o.get('assetProvider')=='google-material' or o.get('uiType') in ('dual-primary','trigger-bar','workspace-topbar','crumb-folder') for o in items):
        license_text=Path(__file__).with_name('assets').joinpath('MATERIAL-SYMBOLS-LICENSE.txt').read_text(encoding='utf-8')
        notice+='<!-- Google Material Symbols, Apache 2.0:\n'+license_text.replace('--','- -')+'\n-->\n'
    if any(o['kind']=='Icon' and not o.get('assetProvider') for o in items):
        license_text=Path(__file__).with_name('assets').joinpath('LUCIDE-LICENSE.txt').read_text(encoding='utf-8')
        notice+='<!-- Legacy SVG icon license:\n'+license_text.replace('--','- -')+'\n-->\n'
    font_urls=set()
    for o in items:
        if o.get('kind')=='Text' and o.get('fontSource')=='google' and not o.get('hidden'):
            try:
                family=o['family'];weight,italic=font_variant(family,float(o.get('weight',400)),bool(o.get('italic')))
                font_urls.add(font_css_url(family,weight,italic))
            except (ValueError,KeyError):pass
    fonts=''.join('<link rel="stylesheet" href="'+html.escape(url,quote=True)+'">' for url in sorted(font_urls))
    title = html.escape(title)
    page_tag = "div" if has_main and not exact else "main"
    page_class = "canvas-page" if exact else "page"
    canvas_open = '<div class="canvas-fit">' if exact else ''
    canvas_close = '</div>' if exact else ''
    canvas_css = f"""
.canvas-fit {{ position:relative; width:100%; max-width:{width}px; margin-inline:auto; aspect-ratio:{width}/{height}; overflow:hidden; container-type:inline-size; }}
.canvas-page {{ position:absolute; top:0; left:0; width:{width}px; height:{height}px; overflow:hidden; isolation:isolate; background:white; transform-origin:top left; transform:scale(var(--canvas-scale,1)); }}
@supports (transform:scale(tan(atan2(1px, 1px)))) and (width:1cqw) {{
  .canvas-page {{ --canvas-scale:tan(atan2(100cqw, {width}px)); }}
}}
.canvas-page > .canvas-item {{ position:absolute; display:block; margin:0; min-width:0; min-height:0; max-width:none; max-height:none; }}
.canvas-page > a.canvas-item {{ text-decoration:none; }}
[data-prototype] {{ cursor:pointer; }}
.canvas-page > button.canvas-item {{ appearance:none; cursor:pointer; }}
.canvas-page > .canvas-item :is(input,select,textarea) {{ width:100%; font:inherit; }}
""" if exact else ''

    navigation_script = """<script>
(() => {
  const page=PAGE_ID, hosted=HOSTED;
  const motion=()=>matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth';
  function arrive(anchor,behavior) {
    if(!anchor){ window.scrollTo({top:0,left:0,behavior});return; }
    const key=page+'/'+anchor;
    const target=[...document.querySelectorAll('[data-anchor-id]')].find(el=>el.dataset.anchorId===key && el.getClientRects().length);
    if(target) target.scrollIntoView({behavior,block:'start',inline:'nearest'});
  }
PROTOTYPE_RUNTIME
  if(hosted){
    let started=false;
    window.addEventListener('message',e=>{
      if(e.source!==parent || !e.data || e.data.page!==page)return;
      if(e.data.kind==='panel-start'&&!started){started=true;start();return;}
      if(e.data.kind!=='panel-arrive')return;
      if(Array.isArray(e.data.values))for(const pair of e.data.values)if(Array.isArray(pair)&&pair.length===2)values.set(pair[0],pair[1]);
      arrive(e.data.anchor,'instant');smartArrival(e.data.transition,e.data.match);
    });
    window.addEventListener('load',()=>parent.postMessage({kind:'panel-ready',page},'*'));
  }else start();
})();
</script>""".replace('PAGE_ID',_script_json(page_id)).replace('HOSTED','true' if in_page_host else 'false').replace('PROTOTYPE_RUNTIME',proto.RUNTIME)

    canvas_script = """<script>
(() => {
  if (window.CSS && CSS.supports('transform','scale(tan(atan2(1px, 1px)))') && CSS.supports('width','1cqw')) return;
  const viewport=document.querySelector('.canvas-fit'), canvas=viewport.firstElementChild;
  function fit() {
    canvas.style.setProperty('--canvas-scale',viewport.getBoundingClientRect().width/canvas.offsetWidth);
  }
  fit();
  if (window.ResizeObserver) new ResizeObserver(fit).observe(viewport);
  else window.addEventListener('resize',fit);
})();
</script>""" if exact else ''

    curve_script = """<script>
(() => {
  function fitCurves() {
    document.querySelectorAll('svg[data-curve]').forEach(svg => {
      const [left,right,base,leading,bend,align] = svg.dataset.curve.split(',').map(Number);
      svg.querySelectorAll('textPath').forEach((text,i) => {
        const path=document.getElementById(text.getAttribute('href').slice(1));
        const span=Math.max(1,text.getComputedTextLength());
        const x=left+Math.max(0,right-left-span)*align, y=base+i*leading;
        path.setAttribute('d', `M${x} ${y} Q${x+span/2} ${y+2*bend} ${x+span} ${y}`);
      });
    });
  }
  fitCurves();
  if(document.fonts)document.fonts.ready.then(fitCurves);
})();
</script>""" if any(o.get('textCurve') for o in items) else ""
    dropdown_script = """<script>
    document.addEventListener('click', (event) => {
      for (const menu of document.querySelectorAll('.nav-disclosure[open]')) {
        if (!menu.contains(event.target) || event.target.closest('.dropdown-item,.mega-item')) menu.open = false;
      }
    });
    document.addEventListener('keydown', (event) => {
      const menu = event.target.closest('.nav-disclosure[open]');
      if (event.key === 'Escape' && menu) {
        event.preventDefault();
        menu.open = false;
        menu.querySelector('summary').focus();
      }
    });
    </script>""" if any(o.get('uiType') in ('dropdown-navbar','mega-navbar') for o in items) else ''
    editorial_script = """<script>
    for (const trigger of document.querySelectorAll('.editorial-trigger[aria-controls]')) {
      const menu = document.getElementById(trigger.getAttribute('aria-controls'));
      if (!menu) continue;
      trigger.addEventListener('click', () => {
        if (menu.open) return;
        menu.showModal();
        trigger.setAttribute('aria-expanded', 'true');
        document.documentElement.classList.add('editorial-menu-open');
      });
      menu.addEventListener('click', (event) => {
        if (event.target.closest('.editorial-close,.editorial-destination')) menu.close();
      });
      menu.addEventListener('close', () => {
        trigger.setAttribute('aria-expanded', 'false');
        if (!document.querySelector('.editorial-overlay[open]')) document.documentElement.classList.remove('editorial-menu-open');
        trigger.focus({preventScroll:true});
      });
    }
    </script>""" if overlay_ids else ''
    command_script = """<script>
    const commandOpeners = [];
    for (const header of document.querySelectorAll('.command-navbar')) {
      const trigger = header.querySelector('.command-trigger'), dialog = header.querySelector('.command-palette');
      if (!trigger || !dialog) continue;
      const input = dialog.querySelector('input');
      const entries = [...dialog.querySelectorAll('.command-results a,.command-results button')];
      trigger.setAttribute('aria-controls',dialog.id);
      trigger.querySelector('kbd').textContent = /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘ K' : 'Ctrl K';
      function filterCommands() {
        const query = input.value.trim().toLowerCase();
        entries.forEach(item => item.hidden = !item.textContent.toLowerCase().includes(query));
        dialog.querySelectorAll('section').forEach(section => section.hidden = !section.querySelector('a:not([hidden]),button:not([hidden])'));
        dialog.querySelector('.command-empty').hidden = entries.some(item => !item.hidden);
      }
      function openCommands() {
        if (!dialog.open && !document.querySelector('dialog[open]')) {
          input.value = ''; filterCommands(); dialog.showModal(); trigger.setAttribute('aria-expanded','true');
        }
        if (dialog.open) input.focus();
      }
      commandOpeners.push(openCommands);
      trigger.addEventListener('click',openCommands);
      input.addEventListener('input',filterCommands);
      dialog.addEventListener('close',() => { trigger.setAttribute('aria-expanded','false'); trigger.focus({preventScroll:true}); });
      dialog.addEventListener('keydown',event => {
        const shown = entries.filter(item => !item.hidden), index = shown.indexOf(document.activeElement);
        if (shown.length && ['ArrowDown','ArrowUp'].includes(event.key) && (event.target===input || index>=0)) {
          event.preventDefault();
          shown[index<0 ? (event.key==='ArrowDown' ? 0 : shown.length-1) : (index+(event.key==='ArrowDown'?1:-1)+shown.length)%shown.length].focus();
        } else if (event.key==='Enter' && event.target===input && shown.length) {
          event.preventDefault(); shown[0].click();
        }
      });
      entries.forEach(item => item.addEventListener('click',() => {
        if (item.dataset.command==='theme') { dialog.classList.toggle('command-dark'); input.focus(); }
        else dialog.close();
      }));
    }
    document.addEventListener('keydown', event => {
      if ((event.metaKey || event.ctrlKey) && !event.altKey && event.key.toLowerCase()==='k' && commandOpeners.length) {
        event.preventDefault(); commandOpeners[0]();
      }
    });
    </script>""" if any(o.get('uiType')=='command-navbar' for o in items) else ''
    workspace_script = """<script>
    for (const bar of document.querySelectorAll('.workspace-topbar')) {
      const toggle=bar.querySelector('.workspace-toggle'), drawer=bar.querySelector('.workspace-drawer');
      if(toggle && drawer){
        toggle.setAttribute('aria-controls',drawer.id);
        toggle.addEventListener('click',()=>{ if(!drawer.open){drawer.showModal();toggle.setAttribute('aria-expanded','true');} });
        drawer.addEventListener('close',()=>{toggle.setAttribute('aria-expanded','false');toggle.focus();});
        drawer.querySelectorAll('a').forEach(link=>link.addEventListener('click',()=>drawer.close()));
      }
      const share=bar.querySelector('.workspace-share'), status=bar.querySelector('.workspace-status');
      share?.addEventListener('click',async()=>{
        try { await navigator.clipboard.writeText(location.href); status.textContent='Link copied'; }
        catch { status.textContent='Copy the page link from your address bar.'; }
        clearTimeout(bar.shareTimer); bar.shareTimer=setTimeout(()=>status.textContent='',3500);
      });
    }
    </script>""" if any(o.get('uiType')=='workspace-topbar' for o in items) else ''
    subnav_script = """<script>
    const stickyBars = [...document.querySelectorAll('.sticky-subnav')].map(bar => ({
      bar, links:[...bar.querySelectorAll('.sticky-tab')].map(link => ({link, target:document.getElementById(link.hash.slice(1))}))
    }));
    let stickyFrame=0;
    function updateStickyBars(){
      stickyFrame=0;
      const root=document.scrollingElement;
      const range=root.scrollHeight-root.clientHeight;
      const fraction=range>0 ? Math.max(0,Math.min(1,root.scrollTop/range)) : 0;
      for(const {bar,links} of stickyBars){
        bar.style.setProperty('--scroll-progress',fraction);
        const threshold=Math.max(0,bar.getBoundingClientRect().bottom)+12;
        const targets=links.filter(item=>item.target).map(item=>({...item,top:item.target.getBoundingClientRect().top})).sort((a,b)=>a.top-b.top);
        let active=targets[0]?.link ?? links[0]?.link;
        for(const item of targets) if(item.top<=threshold || fraction>=0.999) active=item.link;
        for(const {link} of links){
          if(link===active) link.setAttribute('aria-current','location'); else link.removeAttribute('aria-current');
        }
      }
    }
    function scheduleSticky(){ if(!stickyFrame) stickyFrame=requestAnimationFrame(updateStickyBars); }
    addEventListener('scroll',scheduleSticky,{passive:true});
    addEventListener('resize',scheduleSticky);
    addEventListener('load',scheduleSticky);
    if('ResizeObserver' in window) new ResizeObserver(scheduleSticky).observe(document.querySelector('.page'));
    updateStickyBars();
    </script>""" if any(o.get('uiType')=='sticky-subnav' for o in items) else ''
    mini_script = """<script>
    for (const rail of document.querySelectorAll('.mini-sidebar')) {
      const toggle=rail.querySelector('.mini-toggle'), nav=rail.querySelector('.mini-nav');
      if(!toggle || !nav) continue;
      toggle.setAttribute('aria-controls',nav.id);
      toggle.addEventListener('click',()=> {
        const collapsed=rail.classList.toggle('mini-collapsed');
        toggle.setAttribute('aria-expanded',String(!collapsed));
        toggle.setAttribute('aria-label',collapsed?'Expand sidebar':'Collapse sidebar');
      });
    }
    </script>""" if any(o.get('uiType')=='mini-sidebar' for o in items) else ''
    hover_script = """<script>
    for (const rail of document.querySelectorAll('.hover-rail')) {
      const pin=rail.querySelector('.hover-pin');
      if (!pin) continue;
      pin.addEventListener('click',()=>{
        const pinned=rail.classList.toggle('hover-pinned');
        const name=pinned?'Unpin sidebar':'Pin sidebar open';
        pin.setAttribute('aria-pressed',String(pinned));
        pin.setAttribute('aria-label',name);
        pin.title=name;
        const label=pin.querySelector('.hover-label,.fold-label');
        if(label) label.textContent=pinned?'Unpin':pin.dataset.originalLabel;
      });
      pin.dataset.originalLabel=pin.querySelector('.hover-label,.fold-label')?.textContent||'Pin open';
    }
    </script>""" if any(o.get('uiType')=='hover-rail' for o in items) else ''
    dual_script = """<script>
    const dualModules = {
      Messages:['Messages','DIRECT MESSAGES','Inbox','Mentions','Saved'],
      Analytics:['Analytics','REPORTS','Overview','Traffic','Conversions'],
      Settings:['Settings','WORKSPACE','Preferences','Members','Billing']
    };
    for(const shell of document.querySelectorAll('.dual-shell')){
      const panel=shell.querySelector('.dual-secondary'), heading=shell.querySelector('.dual-heading'), links=shell.querySelector('.dual-links');
      const collapse=shell.querySelector('.dual-toggle'), reopen=shell.querySelector('.dual-reopen');
      const buttons=[...shell.querySelectorAll('.dual-module')];
      if(!panel || !heading || !links || !collapse || !reopen) continue;
      const originalHeading=heading.textContent, originalLinks=[...links.childNodes].map(n=>n.cloneNode(true));
      [collapse,reopen,...buttons].forEach(button=>button.setAttribute('aria-controls',panel.id));
      function setCollapsed(state){
        shell.classList.toggle('dual-collapsed',state);panel.hidden=state;
        collapse.setAttribute('aria-expanded',String(!state));reopen.setAttribute('aria-expanded',String(!state));
      }
      collapse.addEventListener('click',()=>{setCollapsed(true);reopen.focus();});
      reopen.addEventListener('click',()=>{setCollapsed(false);collapse.focus();});
      buttons.forEach(button=>button.addEventListener('click',()=>{
        const name=button.getAttribute('aria-label');
        const data=Object.hasOwn(dualModules,name)?dualModules[name]:null;
        buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
        links.replaceChildren();
        if(!data){heading.textContent=originalHeading;links.append(...originalLinks.map(n=>n.cloneNode(true)));}
        else{
          heading.textContent=data[0];
          const group=document.createElement('h2');group.className='dual-group';group.textContent=data[1];links.append(group);
          for(const text of data.slice(2)){
            const a=document.createElement('a');a.className='dual-link';a.href='#'+text.toLowerCase().replaceAll(' ','-');a.textContent=text;links.append(a);
          }
        }
        setCollapsed(false);
      }));
    }
    </script>""" if any(o.get('uiType')=='dual-shell' for o in items) else ''
    drill_script = """<script>
    for (const sidebar of document.querySelectorAll('.drill-sidebar')) {
      const track=sidebar.querySelector('.drill-track');
      const panels=[...track.querySelectorAll('[data-drill-panel]')];
      if(!panels.length) continue;
      const triggers=new Map();
      sidebar.addEventListener('click',event=>{
        const button=event.target.closest('[data-drill-target]');
        if(!button) return;
        const source=button.closest('[data-drill-panel]');
        const index=panels.findIndex(panel=>panel.dataset.drillPanel===button.dataset.drillTarget);
        if(index<0||!source) return;
        const target=panels[index], back=button.classList.contains('drill-back');
        if(!back) triggers.set(target,button);
        target.inert=false;target.removeAttribute('aria-hidden');
        track.style.transform=`translateX(-${index*100}%)`;
        target.scrollTop=0;
        (back && triggers.get(source) ? triggers.get(source) : target.querySelector('.drill-title'))?.focus({preventScroll:true});
        for(const panel of panels) if(panel!==target){panel.inert=true;panel.setAttribute('aria-hidden','true');}
      });
    }
    </script>""" if any(o.get('uiType')=='drill-sidebar' for o in items) else ''
    facet_script = """<script>
    for(const sidebar of document.querySelectorAll('.facet-sidebar')){
      const chips=sidebar.querySelector('.facet-chips'), status=sidebar.querySelector('.facet-status');
      const prices=[...sidebar.querySelectorAll('[data-price]')], brands=[...sidebar.querySelectorAll('[data-facet=brand]')];
      const colors=[...sidebar.querySelectorAll('[data-facet=color]')], stock=sidebar.querySelector('[data-facet=stock]');
      const range={min:0,max:500};
      function sync(){ prices.forEach(input=>input.value=range[input.dataset.price]); }
      function refresh(){
        const state={price:{...range},brands:brands.filter(x=>x.checked).map(x=>x.value),colors:colors.filter(x=>x.getAttribute('aria-pressed')==='true').map(x=>x.value),inStock:Boolean(stock?.checked)};
        chips.replaceChildren();
        function chip(text,remove){ const b=document.createElement('button');b.type='button';b.textContent=text+' ×';b.setAttribute('aria-label','Remove '+text);b.addEventListener('click',()=>{remove();sync();refresh();sidebar.querySelector('.facet-clear')?.focus();});chips.append(b); }
        if(range.min!==0 || range.max!==500) chip('$'+range.min+'–$'+range.max,()=>{range.min=0;range.max=500;});
        brands.filter(x=>x.checked).forEach(x=>chip(x.value,()=>x.checked=false));
        colors.filter(x=>x.getAttribute('aria-pressed')==='true').forEach(x=>chip(x.value,()=>x.setAttribute('aria-pressed','false')));
        if(stock?.checked) chip('In stock',()=>stock.checked=false);
        chips.hidden=!chips.childElementCount;
        status.textContent=chips.childElementCount ? chips.childElementCount+' active filter'+(chips.childElementCount===1?'':'s') : '';
        sidebar.dispatchEvent(new CustomEvent('filterschange',{bubbles:true,detail:state}));
      }
      prices.forEach(input=>input.addEventListener(input.type==='range'?'input':'change',()=>{
        const key=input.dataset.price, value=input.valueAsNumber;
        if(Number.isFinite(value)) range[key]=key==='min'?Math.max(0,Math.min(range.max,value)):Math.max(range.min,Math.min(500,value));
        sync();refresh();
      }));
      [...brands,stock].filter(Boolean).forEach(x=>x.addEventListener('change',refresh));
      colors.forEach(x=>x.addEventListener('click',()=>{x.setAttribute('aria-pressed',String(x.getAttribute('aria-pressed')!=='true'));refresh();}));
      sidebar.querySelector('.facet-clear')?.addEventListener('click',()=>{
        range.min=0;range.max=500;brands.forEach(x=>x.checked=false);colors.forEach(x=>x.setAttribute('aria-pressed','false'));if(stock)stock.checked=false;
        sync();refresh();
      });
    }
    </script>""" if any(o.get('uiType')=='facet-sidebar' for o in items) else ''
    toc_script = """<script>
    const tocDesktop=matchMedia('(min-width:1120px)');
    const tocRails=[...document.querySelectorAll('.toc-rail')];
    function resizeToc(){for(const rail of tocRails){const d=rail.querySelector('.toc-disclosure');if(d)d.open=tocDesktop.matches;}}
    resizeToc();tocDesktop.addEventListener('change',resizeToc);
    let tocFrame=0;
    function updateToc(){
      tocFrame=0;
      const root=document.scrollingElement;
      const nearEnd=root.scrollTop>0 && root.scrollTop+root.clientHeight>=root.scrollHeight-2;
      for(const rail of tocRails){
        const links=[...rail.querySelectorAll('.toc-links a')];
        const entries=links.map(link=>({link,target:document.getElementById(link.hash.slice(1))})).filter(item=>item.target);
        let active=entries[0]?.link;
        for(const item of entries) if(item.target.getBoundingClientRect().top<=Math.min(140,innerHeight*.25)||nearEnd) active=item.link;
        for(const link of links){if(link===active)link.setAttribute('aria-current','location');else link.removeAttribute('aria-current');}
      }
    }
    function scheduleToc(){if(!tocFrame)tocFrame=requestAnimationFrame(updateToc);}
    addEventListener('scroll',scheduleToc,{passive:true});addEventListener('resize',scheduleToc);addEventListener('load',scheduleToc);
    if('ResizeObserver' in window)new ResizeObserver(scheduleToc).observe(document.querySelector('.page'));
    for(const link of document.querySelectorAll('.toc-links a'))link.addEventListener('click',()=>{if(!tocDesktop.matches&&document.getElementById(link.hash.slice(1)))link.closest('.toc-disclosure').open=false;});
    updateToc();
    </script>""" if has_toc else ''
    offcanvas_script = """<script>
    for(const shell of document.querySelectorAll('.offcanvas-shell')){
      const trigger=shell.querySelector('.offcanvas-trigger'), drawer=shell.querySelector('.offcanvas-drawer');
      if(!trigger || !drawer) continue;
      trigger.setAttribute('aria-controls',drawer.id);
      trigger.addEventListener('click',()=>{
        if(drawer.open) return;
        drawer.showModal();trigger.setAttribute('aria-expanded','true');
      });
      const outside=event=>{
        const r=drawer.getBoundingClientRect();
        return event.target===drawer && (event.clientX<r.left||event.clientX>=r.right||event.clientY<r.top||event.clientY>=r.bottom);
      };
      let startedOutside=false;
      drawer.addEventListener('pointerdown',event=>{startedOutside=outside(event);});
      drawer.addEventListener('pointercancel',()=>{startedOutside=false;});
      drawer.addEventListener('click',event=>{
        if(event.target.closest('.offcanvas-close,.offcanvas-links a') || (startedOutside && outside(event))) drawer.close();
        startedOutside=false;
      });
      drawer.addEventListener('close',()=>{trigger.setAttribute('aria-expanded','false');trigger.focus({preventScroll:true});});
    }
    </script>""" if any(o.get('uiType')=='offcanvas-shell' for o in items) else ''
    kit_script = """<script>
    document.querySelectorAll('button.kit-toggle').forEach(button=>button.addEventListener('click',()=>{
      button.setAttribute('aria-pressed',String(button.getAttribute('aria-pressed')!=='true'));
    }));
    </script>""" if any(o.get('uiType')=='kit-toggle' for o in items) else ''
    return f'''<!doctype html>
{notice}<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>{fonts}
<style>
:root {{ --space-unit: 4px; --gutter: clamp(16px, 12px + 1.5vw, 32px); --container-max: 1280px; --section-gap: calc(2 * var(--space-unit)); }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font: 16px system-ui, sans-serif; }}
.page {{ position: relative; max-width: {width}px; margin-inline: auto; aspect-ratio: {width}/{height}; }}
.object {{ position: absolute; left: calc(var(--sx) * 100%); top: calc(var(--sy) * 100%); width: calc(var(--sw) * 100%); height: calc(var(--sh) * 100%); background: var(--fill); }}
.ellipse {{ border-radius: 50%; }}
.text {{ background: transparent; color: var(--ink); padding: var(--pad); overflow-wrap: anywhere; overflow: hidden; }}
 .text {{ margin:0; }}
.frame.split-navbar {{ display:grid; grid-template-columns:minmax(0,1fr) auto minmax(0,1fr); align-items:center; gap:12px; min-height:72px; height:auto; padding:0 32px; }}
.split-navbar > div {{ display:flex; align-items:center; gap:24px; min-width:0; }}
.split-navbar .nav-start {{ justify-self:start; }}
.split-navbar .nav-center {{ justify-self:center; }}
.split-navbar .nav-end {{ justify-self:end; }}
.split-navbar a {{ display:inline-flex; align-items:center; justify-content:center; min-height:44px; text-decoration:none; overflow-wrap:anywhere; }}
.split-navbar a:not(.nav-action):hover {{ text-decoration:underline; }}
.split-navbar a.nav-logo {{ letter-spacing:.06em; }}
.split-navbar a.nav-action {{ padding:0 14px; white-space:nowrap; }}
@media(max-width:680px) {{
  .frame.split-navbar {{ grid-template-columns:minmax(0,1fr) minmax(0,1fr); padding:8px 16px; gap:8px; }}
  .split-navbar .nav-center {{ grid-column:1/-1; grid-row:1; }}
  .split-navbar .nav-start,.split-navbar .nav-end {{ grid-row:2; flex-wrap:wrap; gap:8px; }}
}}
.with-lucide {{ display:inline-flex; align-items:center; gap:8px; }}
.template-lucide {{ display:inline-flex; flex:0 0 auto; width:var(--icon-width,20px); height:var(--icon-height,20px); align-items:center; justify-content:center; }}
.template-lucide svg {{ display:block; width:100%; height:100%; }}
.with-lucide:is(.drill-next,.tree-folder,.dropdown-trigger,.mega-trigger)::before,.with-lucide:is(.drill-next,.tree-folder,.dropdown-trigger,.mega-trigger)::after {{ content:none; }}
.tree-folder.with-lucide .template-lucide {{ order:-1; transform:rotate(-90deg); }}
.tree-sidebar details[open] > .tree-folder.with-lucide .template-lucide {{ transform:none; }}
.nav-disclosure[open] > .with-lucide .template-lucide {{ transform:rotate(180deg); }}
.mini-collapsed .fold-label {{ position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }}
@media(min-width:768px) {{
 .page > .hover-rail .fold-label {{ opacity:0; transition:opacity .15s ease; }}
 .page > .hover-rail:is(:focus-within,.hover-pinned) .fold-label {{ opacity:1; }}
}}
@media(min-width:768px) and (hover:hover) and (pointer:fine) {{ .page > .hover-rail:hover .fold-label {{ opacity:1; transition-delay:.12s; }} }}
.lucide-busy .template-lucide {{ animation:kit-spin .75s linear infinite; }}
@media(prefers-reduced-motion:reduce) {{ .lucide-busy .template-lucide {{ animation:none; }} }}
button.template-node.kit-button {{ display:inline-flex; align-items:center; justify-content:center; gap:8px; width:min(var(--kit-width),100%); height:auto; min-height:var(--kit-height); padding:0; border:1px solid transparent; line-height:1.2; overflow:visible; max-width:100%; }}
button.template-node.kit-outline {{ border-color:#64748b; }}
button.template-node.kit-text {{ text-decoration:underline; }}
button.template-node.kit-elevated {{ box-shadow:0 2px 8px #0f172a26; }}
button.kit-button:not(:disabled):hover {{ filter:brightness(.94); }}
button:is(.kit-ghost,.kit-text,.kit-outline):not(:disabled):hover {{ background:#eff6ff; }}
button.kit-button:not(:disabled):active {{ box-shadow:inset 0 0 0 2px currentColor; }}
button.kit-toggle[aria-pressed=true] {{ background:#1d4ed8;color:#fff; }}
button.kit-button:disabled {{ cursor:default; }}
.kit-spinner {{ width:1em; height:1em; border:2px solid currentColor; border-inline-end-color:transparent; border-radius:50%; animation:kit-spin .75s linear infinite; }}
@keyframes kit-spin {{ to {{ transform:rotate(360deg); }} }}
@media(pointer:coarse) {{ button.template-node.kit-button {{ width:min(max(44px,var(--kit-width)),100%); min-height:max(44px,var(--kit-height)); }} }}
@media(prefers-reduced-motion:reduce) {{ .kit-spinner {{ animation:none; }} }}
html:has(.offcanvas-drawer[open]),html:has(.offcanvas-drawer[open]) body {{ overflow:hidden; }}
.frame.offcanvas-shell {{ display:block; height:auto; min-height:44px; padding:0; background:transparent; }}
.offcanvas-shell > .offcanvas-trigger {{ min-height:44px; border:0; padding-inline:14px; cursor:pointer; }}
.offcanvas-shell > dialog.offcanvas-drawer {{ position:fixed; inset:0 auto 0 0; width:min(280px,85vw); height:100%; height:100dvh; max-width:none; max-height:none; min-height:0; margin:0; padding:20px 16px; border:0 !important; border-radius:0 !important; background:#fff; box-shadow:8px 0 28px #0000001f !important; overflow:auto; overscroll-behavior:contain; transform:translateX(-100%); transition:transform .28s cubic-bezier(.4,0,.2,1),display .28s allow-discrete,overlay .28s allow-discrete; }}
.offcanvas-shell > dialog.offcanvas-drawer:not([open]) {{ display:none; }}
.offcanvas-shell > dialog.offcanvas-drawer[open] {{ display:grid; grid-template-columns:minmax(0,1fr) 44px; align-content:start; align-items:center; gap:12px; transform:translateX(0); }}
@starting-style {{ .offcanvas-shell > dialog.offcanvas-drawer[open] {{ transform:translateX(-100%); }} }}
.offcanvas-drawer::backdrop {{ background:rgb(17 24 39 / 45%); }}
.offcanvas-drawer .offcanvas-brand {{ display:flex; align-items:center; min-height:44px; }}
.offcanvas-drawer .offcanvas-close {{ min-height:44px; border:0; cursor:pointer; font-size:22px !important; }}
.offcanvas-drawer > .frame.offcanvas-links {{ grid-column:1/-1; min-height:0; display:flex; flex-direction:column; gap:6px; padding-top:12px; border-top:1px solid #e5e7eb; }}
.offcanvas-links :is(.offcanvas-link,.offcanvas-current) {{ display:flex; align-items:center; flex:0 0 auto; min-height:44px; padding-inline:10px; text-decoration:none; }}
.offcanvas-links .offcanvas-link:hover {{ background:#f1f5f9; }}
@media(prefers-reduced-motion:reduce) {{ .offcanvas-shell > dialog.offcanvas-drawer {{ transition:none; }} }}
.frame.toc-rail {{ display:block; width:100%; min-height:0; height:auto; padding:8px 12px; background:white; }}
.toc-disclosure > summary {{ padding:8px 0; color:#0f172a; font-size:14px; font-weight:700; cursor:pointer; }}
.toc-disclosure > .frame.toc-links {{ display:flex; flex-direction:column; gap:0; min-height:0; margin:6px 0; padding:0; border-inline-start:2px solid #e5e7eb; }}
.toc-links :is(.toc-link,.toc-active,.toc-sub) {{ position:relative; inset:auto; width:auto; height:auto; min-height:36px; display:flex; align-items:center; margin-inline-start:-2px; padding:6px 10px 6px 14px; border-inline-start:2px solid transparent; color:#475569; text-decoration:none; font-size:13px; line-height:1.4; }}
.toc-links .toc-sub {{ padding-inline-start:28px; color:#64748b; }}
.toc-links a:hover {{ color:#0f172a; text-decoration:underline; }}
.toc-links a[aria-current=location] {{ color:#1d4ed8; border-inline-start-color:#2563eb; font-weight:600; }}
[data-toc-target] {{ scroll-margin-top:80px; }}
@media(min-width:1120px) {{
 body:has(.page > .toc-rail) {{ padding-inline-end:244px; }}
 .page:has(> .toc-rail) {{ display:flow-root; }}
 .page > .frame.toc-rail {{ position:sticky; top:32px; left:auto; float:right; margin-inline-end:-236px; width:220px; max-height:calc(100dvh - 64px); overflow:auto; z-index:22; }}
 .toc-disclosure > summary {{ list-style:none; pointer-events:none; }}
 .toc-disclosure > summary::-webkit-details-marker {{ display:none; }}
}}
@media(max-width:1119px) {{
 .page:has(> .toc-rail) {{ display:flow-root; }}
 .page > .frame.toc-rail {{ position:relative; inset:auto; margin-bottom:16px; }}
}}
@media(max-width:767px) {{
 .page:has(> .toc-rail) {{ display:grid; }}
 .page > .toc-rail {{ order:-1; }}
}}
.frame.facet-sidebar {{ display:grid; grid-template-columns:minmax(0,1fr) auto; align-content:start; gap:8px; width:min(100%,280px); height:auto; min-height:0; padding:16px; background:#fff; }}
.facet-sidebar > .facet-heading {{ grid-column:1; grid-row:1; min-height:44px; display:flex; align-items:center; }}
.facet-sidebar > .facet-clear {{ grid-column:2; grid-row:1; min-height:44px; border:0; cursor:pointer; }}
.facet-sidebar > :is(.facet-group,.facet-chips,.facet-status) {{ grid-column:1/-1; }}
.facet-sidebar > details.facet-group {{ display:block; min-height:0; padding-block:8px; border-bottom:1px solid #e2e8f0; }}
.facet-group > .facet-summary,.facet-more > summary {{ cursor:pointer; min-height:32px; }}
.facet-group .facet-min,.facet-group .facet-max {{ display:inline-block; width:calc(50% - 4px); padding-inline-end:4px; min-height:0; }}
.facet-min label,.facet-max label,.facet-range label {{ display:grid; gap:2px; font-size:12px; }}
.facet-group input[type=number] {{ width:100%; min-height:36px; padding:4px; border:1px solid #cbd5e1; border-radius:6px; }}
.facet-group .facet-range {{ display:grid; gap:4px; min-height:0; }}
.facet-range input {{ width:100%; }}
.facet-brand-row {{ display:flex; align-items:center; min-height:32px; gap:8px; cursor:pointer; }}
.facet-count {{ margin-inline-start:auto; font-size:12px; color:#64748b; }}
.facet-group button.facet-swatch {{ display:inline-block; width:32px; height:32px; min-height:32px; border:1px solid #cbd5e1; border-radius:50% !important; margin:4px; cursor:pointer; }}
.facet-swatch[aria-pressed=true] {{ outline:2px solid #2563eb; outline-offset:2px; }}
.facet-chips {{ display:flex; flex-wrap:wrap; gap:6px; }}
.facet-chips[hidden] {{ display:none; }}
.facet-chips button {{ border:0; border-radius:9999px; background:#dbeafe; color:#1e3a8a; padding:6px 10px; cursor:pointer; }}
.facet-sidebar .facet-status {{ font-size:12px; color:#475569; }}
@media(min-width:768px) {{
 body:has(.page > .facet-sidebar) {{ padding-inline-start:280px; }}
 .page > .frame.facet-sidebar {{ position:fixed; inset:0 auto auto 0; width:280px; height:100vh; height:100dvh; overflow-y:auto; z-index:46; }}
}}
.frame.drill-sidebar {{ display:block; width:min(100%,260px); height:280px; min-height:0; overflow:hidden; padding:0; background:#fff; }}
.drill-sidebar > .drill-track {{ display:flex; width:100%; height:100%; transition:transform .25s cubic-bezier(.4,0,.2,1); }}
.drill-track > .frame.drill-panel {{ position:relative; inset:auto; display:flex; flex:0 0 100%; flex-direction:column; gap:4px; width:100%; min-width:100%; height:100%; min-height:0; padding:12px 14px; border:none !important; overflow-y:auto; overscroll-behavior:contain; }}
.drill-panel .drill-title {{ flex:0 0 auto; display:flex; align-items:center; min-height:44px; }}
.drill-panel :is(.drill-link,.drill-next,.drill-back) {{ flex:0 0 auto; display:flex; align-items:center; justify-content:space-between; padding:0 8px; min-height:44px; width:100%; border:0; text-align:left; text-decoration:none; }}
.drill-panel :is(.drill-next,.drill-back) {{ cursor:pointer; }}
.drill-panel .drill-next::after {{ content:"›" / ""; font-size:20px; }}
.drill-panel .drill-back {{ position:sticky; top:0; z-index:1; background:white; }}
.drill-panel .drill-link:hover,.drill-panel .drill-back:hover {{ background:#f1f5f9; }}
@media(min-width:768px) {{
 body:has(.page > .drill-sidebar) {{ padding-inline-start:260px; }}
 .page > .frame.drill-sidebar {{ position:fixed; inset:0 auto auto 0; width:260px; height:100vh; height:100dvh; z-index:46; }}
}}
@media(prefers-reduced-motion:reduce) {{ .drill-sidebar > .drill-track {{ transition:none; }} }}
.frame.dual-shell {{ display:grid; grid-template-columns:64px minmax(0,220px); align-items:stretch; gap:0; width:min(100%,284px); height:auto; min-height:320px; padding:0; }}
.frame.dual-shell.dual-collapsed {{ width:64px; grid-template-columns:64px; }}
.dual-shell > .frame.dual-primary {{ display:flex; flex-direction:column; align-items:center; gap:8px; padding:14px 0; min-height:0; overflow:auto; }}
.dual-primary :is(.dual-module,.dual-avatar,.dual-reopen) {{ flex:0 0 44px; width:44px; min-height:44px; display:grid; place-items:center; border:0; border-radius:8px; padding:0; }}
.dual-primary .dual-module,.dual-reopen {{ background:transparent !important; color:#fff; cursor:pointer; }}
.dual-primary .dual-module[aria-pressed=true],.dual-primary .dual-module:hover,.dual-reopen:hover {{ background:#374151 !important; }}
.dual-primary .dual-avatar {{ margin-top:auto; border-radius:50% !important; }}
.dual-primary .dual-reopen {{ display:none; order:1; font-size:22px; }}
.dual-collapsed .dual-primary .dual-reopen {{ display:grid; }}
.dual-shell > .frame.dual-secondary {{ display:grid; grid-template-columns:minmax(0,1fr) 44px; grid-template-rows:auto minmax(0,1fr); align-items:start; gap:8px; padding:14px; border-inline-end:1px solid #e5e7eb; min-height:0; }}
.dual-shell > .dual-secondary[hidden] {{ display:none; }}
.dual-secondary .dual-heading {{ display:flex; align-items:center; min-height:44px; }}
.dual-secondary .dual-toggle {{ min-height:44px; border:0; cursor:pointer; }}
.dual-secondary > .frame.dual-links {{ grid-column:1/-1; display:flex; flex-direction:column; gap:4px; min-height:0; overflow-y:auto; }}
.dual-links .dual-group {{ margin:0; padding:8px; font-size:11px; font-weight:700; color:#64748b; }}
.dual-links :is(.dual-link,.dual-current) {{ display:flex; align-items:center; padding:0 8px; min-height:44px; font-size:14px; color:#334155; text-decoration:none; border-radius:6px; }}
.dual-links .dual-link:hover {{ background:#e2e8f0; }}
@media(min-width:768px) {{
 body:has(.page > .dual-shell) {{ padding-inline-start:284px; }}
 body:has(.page > .dual-shell.dual-collapsed) {{ padding-inline-start:64px; }}
 .page > .frame.dual-shell {{ position:fixed; inset:0 auto auto 0; height:100vh; height:100dvh; z-index:45; }}
}}
.frame.tree-sidebar {{ display:flex; flex-direction:column; gap:8px; padding:14px; height:auto; min-height:0; background:#fff; }}
.tree-sidebar > .tree-title {{ display:flex; align-items:center; min-height:44px; flex:0 0 auto; }}
.tree-sidebar > .tree-nav {{ display:flex; flex-direction:column; flex:1 1 auto; gap:2px; min-height:0; }}
.tree-sidebar :is(details.tree-branch,details.tree-branch-closed) {{ display:block; min-height:0; }}
.tree-sidebar details > .frame.tree-children {{ min-height:0; display:flex; flex-direction:column; gap:2px; margin-inline-start:5px; padding-inline-start:8px; border-inline-start:1px solid #e5e7eb; }}
.tree-sidebar details:not([open]) > .tree-children {{ display:none; }}
.tree-sidebar :is(.tree-folder,.tree-link,.tree-active) {{ display:flex; align-items:center; gap:6px; flex:0 0 auto; min-height:44px; padding-inline:8px; text-decoration:none; border-radius:6px !important; }}
.tree-sidebar .tree-folder {{ cursor:pointer; list-style:none; }}
.tree-folder::-webkit-details-marker {{ display:none; }}
.tree-folder::before {{ content:"▸"; flex:none; color:#64748b; transition:transform .15s ease; }}
.tree-sidebar details[open] > .tree-folder::before {{ transform:rotate(90deg); }}
.tree-sidebar :is(.tree-folder,.tree-link):hover {{ background:#f1f5f9; }}
@media(min-width:768px) {{
 body:has(.page > .tree-sidebar) {{ padding-inline-start:260px; }}
 .page > .frame.tree-sidebar {{ position:fixed; inset:0 auto auto 0; width:260px; height:100vh; height:100dvh; z-index:44; }}
 .page > .tree-sidebar > .tree-nav {{ overflow-y:auto; overscroll-behavior:contain; }}
}}
@media(prefers-reduced-motion:reduce) {{ .tree-folder::before {{ transition:none; }} }}
.frame.hover-rail {{ display:flex; flex-direction:column; gap:12px; height:auto; min-height:0; width:100%; padding:12px; background:#fff; }}
.hover-rail > :is(.hover-header,.hover-nav) {{ display:flex; flex-flow:column nowrap; min-height:0; gap:6px; }}
.hover-rail :is(.hover-brand,.hover-link,.hover-active,.hover-pin) {{ display:flex; align-items:center; gap:12px; flex:0 0 auto; min-height:44px; padding-inline:10px; text-decoration:none; white-space:nowrap; }}
.hover-icon {{ display:grid; place-items:center; flex:0 0 22px; }}
.hover-rail .hover-link:hover {{ background:#f1f5f9; }}
.hover-rail .hover-pin {{ border:0; cursor:pointer; }}
.hover-rail .hover-pin[aria-pressed=true] {{ background:#dbeafe; }}
@media(min-width:768px) {{
 body:has(.page > .hover-rail) {{ padding-inline-start:68px; }}
 body:has(.page > .hover-rail.hover-pinned) {{ padding-inline-start:240px; }}
 .page > .frame.hover-rail {{ position:fixed; inset:0 auto auto 0; width:68px; height:100vh; height:100dvh; z-index:43; overflow:hidden; transition:width .22s ease,box-shadow .22s ease; }}
 .page > .hover-rail > .hover-nav {{ overflow-y:auto; overflow-x:hidden; }}
 .page > .hover-rail .hover-label {{ opacity:0; transition:opacity .15s ease; }}
 .page > .frame.hover-rail:is(:focus-within,.hover-pinned) {{ width:240px; box-shadow:8px 0 24px #00000014; }}
 .page > .hover-rail:is(:focus-within,.hover-pinned) .hover-label {{ opacity:1; }}
 .page > .hover-rail > .hover-pin {{ margin-top:auto; }}
}}
@media(min-width:768px) and (hover:hover) and (pointer:fine) {{
 .page > .frame.hover-rail:hover {{ width:240px; box-shadow:8px 0 24px #00000014; transition-delay:.12s; }}
 .page > .hover-rail:hover .hover-label {{ opacity:1; transition-delay:.12s; }}
}}
@media(max-width:767px) {{ .hover-rail > .hover-pin {{ display:none; }} }}
@media(prefers-reduced-motion:reduce) {{ .page > .frame.hover-rail,.page > .hover-rail .hover-label {{ transition:none; }} }}
body:has(.page > .inset-sidebar) {{ background:#f3f4f6; }}
.frame.inset-sidebar {{ display:flex; flex-direction:column; gap:16px; height:auto; min-height:0; padding:16px; background:#fff; border:1px solid #0000000f !important; border-radius:16px !important; box-shadow:0 4px 20px #0000000a !important; }}
.inset-sidebar > .frame.inset-nav {{ display:flex; flex-flow:column nowrap; gap:4px; flex:1 1 auto; min-height:0; }}
.inset-sidebar :is(.inset-brand,.inset-link,.inset-active,.inset-user) {{ display:flex; align-items:center; gap:10px; flex:0 0 auto; min-height:44px; padding-inline:10px; text-decoration:none; }}
.inset-sidebar .inset-link:hover {{ background:#f1f5f9; }}
.inset-icon {{ display:grid; place-items:center; flex:0 0 24px; }}
.inset-user .inset-icon {{ height:26px; border-radius:50%; background:#e0e7ff; color:#4338ca; font-size:11px; }}
@media(min-width:768px) {{
 body:has(.page > .inset-sidebar) {{ padding:16px 16px 16px 272px; }}
 .page:has(> .inset-sidebar) {{ min-height:calc(100vh - 32px); background:#fff; border:1px solid #0000000f; border-radius:16px; }}
 .page > .frame.inset-sidebar {{ position:fixed; inset:16px auto auto 16px; width:240px; height:calc(100vh - 32px); height:calc(100dvh - 32px); z-index:42; }}
 .page > .inset-sidebar > .inset-nav {{ overflow-y:auto; overscroll-behavior:contain; }}
 .page > .inset-sidebar > .inset-user {{ margin-top:auto; min-height:52px; }}
}}
.frame.mini-sidebar {{ --rail-size:248px; display:flex; flex-direction:column; gap:16px; width:min(100%,var(--rail-size)); height:auto; min-height:0; padding:12px; background:#fff; transition:width .25s ease; }}
.frame.mini-sidebar.mini-collapsed {{ --rail-size:68px; }}
.mini-sidebar > .frame.mini-header {{ display:flex; flex-direction:row; align-items:center; justify-content:space-between; min-height:44px; flex:0 0 auto; }}
.mini-sidebar > .frame.mini-nav {{ display:flex; flex-direction:column; gap:6px; min-height:0; }}
.mini-sidebar .mini-brand,.mini-sidebar :is(.mini-link,.mini-active) {{ display:flex; align-items:center; gap:10px; min-height:44px; padding-inline:8px; white-space:nowrap; text-decoration:none; }}
.mini-sidebar .mini-toggle {{ flex:0 0 44px; min-height:44px; border:0; cursor:pointer; }}
.mini-sidebar .mini-link:hover {{ background:#f1f5f9; }}
.mini-sidebar .mini-icon {{ display:grid; flex:0 0 24px; place-items:center; }}
.mini-collapsed .mini-header {{ justify-content:center !important; }}
.mini-collapsed .mini-brand {{ display:none; }}
.mini-collapsed :is(.mini-link,.mini-active) {{ justify-content:center; padding-inline:0; }}
.mini-collapsed .mini-label {{ position:absolute; width:1px; height:1px; padding:0; overflow:hidden; clip-path:inset(50%); }}
.mini-collapsed :is(.mini-link,.mini-active):is(:hover,:focus-visible)::after {{ content:attr(data-tooltip); position:absolute; left:calc(100% + 8px); z-index:1; padding:5px 10px; border-radius:6px; background:#111827; color:#fff; font-size:12px; pointer-events:none; }}
@media(min-width:768px) {{
 body:has(.page > .mini-sidebar) {{ padding-inline-start:248px; transition:padding-inline-start .25s ease; }}
 body:has(.page > .mini-sidebar.mini-collapsed) {{ padding-inline-start:68px; }}
 .page > .frame.mini-sidebar {{ position:fixed; inset:0 auto auto 0; height:100vh; height:100dvh; z-index:41; }}
}}
@media(prefers-reduced-motion:reduce) {{ .frame.mini-sidebar,body:has(.page > .mini-sidebar) {{ transition:none; }} }}
.frame.dock-sidebar {{ display:flex; flex-direction:column; gap:12px; padding:16px; height:auto; min-height:0; width:100%; background:#fff; }}
.dock-sidebar > .dock-brand {{ display:flex; align-items:center; gap:10px; flex:0 0 auto; min-height:44px; }}
.dock-sidebar > .frame.dock-nav {{ display:flex; flex-direction:column; gap:2px; flex:1 1 auto; min-height:0; }}
.dock-sidebar > .frame.dock-footer {{ display:flex; flex-direction:column; gap:2px; flex:0 0 auto; min-height:0; padding-top:8px; border-top:1px solid #e2e8f0; }}
.dock-sidebar .dock-group {{ display:flex; align-items:center; min-height:30px; flex:0 0 auto; padding-inline:8px; letter-spacing:.06em; }}
.dock-sidebar :is(.dock-link,.dock-active,.dock-user) {{ display:flex; align-items:center; gap:10px; flex:0 0 auto; min-height:44px; padding-inline:8px; text-decoration:none; }}
.dock-sidebar .dock-link:hover {{ background:#f1f5f9; }}
.dock-icon {{ display:grid; flex:0 0 24px; place-items:center; }}
.dock-user .dock-icon {{ height:26px; border-radius:50%; background:#dbeafe; color:#1d4ed8; font-size:11px; font-weight:700; }}
@media(min-width:768px) {{
 body:has(.page > .dock-sidebar) {{ padding-inline-start:256px; }}
 .page > .frame.dock-sidebar {{ position:fixed; inset:0 auto auto 0; width:256px; z-index:40; height:100vh; height:100dvh; }}
 .page > .dock-sidebar > .dock-nav {{ overflow-y:auto; overscroll-behavior:contain; }}
 .page > .dock-sidebar > .dock-footer {{ margin-top:auto; }}
}}
.frame.sidebar-template {{ display:flex; flex-direction:column; gap:8px; height:auto; min-height:0; padding:16px; }}
.sidebar-template > .frame.sidebar-links {{ display:flex; flex-direction:column; gap:4px; min-height:0; }}
.sidebar-template .sidebar-group {{ min-height:32px; display:flex; align-items:center; letter-spacing:.06em; }}
.sidebar-template :is(.sidebar-link,.sidebar-current) {{ display:flex; align-items:center; min-height:44px; padding-inline:8px; border-radius:8px; text-decoration:none; }}
.sidebar-template .sidebar-link:hover {{ background:#e2e8f0; }}
@media(max-width:767px) {{ .frame.sidebar-template {{ width:100%; }} }}
.page:has(> .sticky-subnav) {{ display:flow-root; }}
.frame.sticky-subnav {{ position:sticky; top:var(--subnav-offset,0px); left:calc(var(--sx)*100%); z-index:30; width:calc(var(--sw)*100%); height:auto; min-height:51px; display:block; padding:0; margin-top:calc(var(--sy) * {height} / {width} * min(100vw,{width}px)); background:#fff; }}
@supports (backdrop-filter:blur(10px)) {{ .frame.sticky-subnav {{ background:rgb(255 255 255 / 92%); backdrop-filter:blur(10px); }} }}
.sticky-tab-row {{ display:flex; align-items:stretch; gap:clamp(18px,3vw,28px); min-height:48px; max-width:1200px; padding-inline:clamp(12px,3vw,24px); margin:auto; overflow-x:auto; scrollbar-width:thin; }}
.sticky-tab-row .sticky-tab {{ position:relative; inset:auto; display:inline-flex; flex:0 0 auto; align-items:center; width:auto; height:auto; min-height:44px; color:#475569; white-space:nowrap; text-decoration:none; border-bottom:2px solid transparent; }}
.sticky-tab-row .sticky-tab[aria-current=location] {{ color:#1d4ed8; border-bottom-color:#2563eb; }}
.sticky-tab-row .sticky-tab:focus-visible {{ outline-offset:-3px; }}
.sticky-progress-rail {{ height:3px; background:#e2e8f0; }}
.sticky-progress-fill {{ height:100%; background:#2563eb; transform:scaleX(var(--scroll-progress,0)); transform-origin:left; transition:transform .1s linear; }}
[data-subnav-target] {{ scroll-margin-top:calc(68px + var(--subnav-offset,0px)); }}
@media(max-width:767px) {{
 .page:has(> .sticky-subnav) {{ display:grid; }}
 .frame.sticky-subnav {{ width:100%; left:auto; margin-top:0; }}
}}
@media(prefers-reduced-motion:reduce) {{ .sticky-progress-fill {{ transition:none; }} }}
.frame.workspace-topbar {{ display:flex; flex-flow:row nowrap; align-items:center; gap:8px; min-height:52px; height:auto; padding:0 clamp(6px,2vw,20px); z-index:23; }}
.workspace-topbar > button.text {{ flex:0 0 auto; min-height:44px; padding:0 8px; border:0; cursor:pointer; }}
.workspace-topbar .workspace-toggle {{ width:44px; }}
.workspace-topbar > .workspace-avatar {{ flex:0 0 34px; min-height:34px; display:grid; place-items:center; border-radius:50% !important; }}
.workspace-topbar > .frame.workspace-crumbs {{ display:flex; flex-flow:row nowrap; align-items:center; flex:1 1 0; gap:8px; min-width:0; min-height:44px; }}
.crumb-piece {{ display:flex; align-items:center; min-width:0; gap:8px; }}
.workspace-crumbs a,.workspace-crumbs .crumb-current {{ position:relative; inset:auto; width:auto; height:auto; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; text-decoration:none; }}
.workspace-crumbs a:hover {{ text-decoration:underline; }}
.crumb-separator {{ color:#64748b; }}
.crumb-overflow,.crumb-compact-separator {{ display:none; }}
.workspace-topbar > dialog.workspace-drawer {{ position:fixed; inset:0 auto 0 0; margin:0; height:100%; max-height:none; width:min(85vw,320px); max-width:none; padding:20px; border:0; color:#0f172a; }}
.workspace-drawer nav {{ display:grid; gap:12px; padding-block:20px; }}
.workspace-status:not(:empty) {{ position:absolute; inset:100% 12px auto auto; padding:8px 12px; background:#0f172a; color:white; border-radius:8px; }}
@media(max-width:680px) {{
  .frame.workspace-topbar {{ position:relative; inset:auto; gap:4px; }}
  .workspace-topbar > .frame.workspace-crumbs,.crumb-piece {{ gap:4px; }}
  .crumb-middle {{ display:none; }}
  .crumb-overflow,.crumb-compact-separator {{ display:block; flex:none; }}
  .crumb-overflow summary {{ cursor:pointer; list-style:none; padding:8px 4px; }}
  .crumb-overflow summary::-webkit-details-marker {{ display:none; }}
.crumb-overflow summary svg {{ vertical-align:middle; width:16px; height:16px; }}
  .crumb-overflow > a {{ position:absolute; inset:100% auto auto 16px; z-index:1; display:block; padding:12px; border:1px solid #e2e8f0; border-radius:8px; background:white; }}
}}
.frame.command-navbar {{ display:grid; grid-template-columns:minmax(0,1fr) minmax(0,480px) minmax(0,1fr); align-items:center; gap:0; height:auto; min-height:60px; padding:0 24px; }}
.command-navbar > .command-brand {{ grid-column:1; text-decoration:none; }}
.command-navbar > button.command-trigger {{ grid-column:2; display:flex; align-items:center; justify-content:space-between; gap:12px; min-width:0; min-height:44px; padding:0 12px; border:1px solid #e5e7eb; border-radius:8px !important; cursor:pointer; }}
.command-trigger span {{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.command-trigger kbd {{ flex:none; padding:2px 6px; border:1px solid #cbd5e1; border-radius:4px; background:white; color:#334155; }}
.command-navbar > .command-bell,.command-navbar > .command-avatar {{ grid-column:3; grid-row:1; justify-self:end; }}
.command-navbar > .command-bell {{ margin-inline-end:40px; padding-inline:8px; }}
.command-navbar > .command-avatar {{ display:grid; place-items:center; width:36px; height:36px; min-height:36px; border-radius:50% !important; }}
.command-navbar > dialog.command-palette {{ position:fixed; inset:0; width:min(92vw,560px); max-height:80vh; margin:auto; padding:16px; overflow:auto; border:1px solid #cbd5e1; border-radius:14px; background:white; color:#0f172a; }}
.command-palette::backdrop {{ background:#0f172a88; }}
.command-navbar > dialog.command-dark {{ background:#0f172a; color:#fff; }}
.command-find {{ display:flex; gap:8px; align-items:center; }}
.command-find input {{ flex:1; min-width:0; }}
.command-find form button,.command-results button {{ color:inherit; background:transparent; border:1px solid currentColor; border-radius:8px; }}
.command-results h2 {{ font-size:13px; margin-block:12px 4px; }}
.command-results a,.command-results button {{ display:flex; align-items:center; min-height:44px; color:inherit; padding:0 10px; text-decoration:none; }}
.command-results :is(a,button):hover {{ background:#64748b22; }}
.command-palette [hidden] {{ display:none !important; }}
@media(max-width:680px) {{
 .frame.command-navbar {{ grid-template-columns:1fr auto; padding:8px 12px; gap:4px; }}
 .command-navbar > button.command-trigger {{ grid-column:1/-1; grid-row:2; }}
 .command-navbar > .command-bell,.command-navbar > .command-avatar {{ grid-column:2; }}
}}
.frame.editorial-top {{ position:fixed; inset:0 0 auto; z-index:100; display:flex; flex-flow:row nowrap; justify-content:space-between; align-items:center; width:100%; height:76px; min-height:76px; padding:0 clamp(16px,4vw,40px); background:transparent; pointer-events:none; }}
.editorial-top > a.text,.editorial-top > button.text {{ display:inline-flex; align-items:center; flex:0 0 auto; min-height:44px; pointer-events:auto; text-decoration:none; }}
.editorial-brand {{ letter-spacing:.08em; }}
.editorial-trigger,.editorial-close {{ cursor:pointer; border:0; }}
html.editorial-menu-open,html.editorial-menu-open body {{ overflow:hidden; }}
.editorial-top > dialog.editorial-overlay {{ position:fixed; inset:0; width:100%; height:100%; height:100dvh; max-width:none; max-height:none; margin:0; padding:clamp(20px,5vw,72px); border:0; background:var(--fill); color:white; overflow:auto; overscroll-behavior:contain; pointer-events:auto; }}
.editorial-top > .editorial-overlay:not([open]) {{ display:none; }}
.editorial-top > .editorial-overlay[open] {{ display:block; animation:editorial-enter .28s ease-out both; }}
.editorial-overlay::backdrop {{ background:#111827; }}
.editorial-overlay > .editorial-close {{ display:block; margin-inline-start:auto; min-height:44px; padding-inline:16px; border:1px solid #94a3b8; border-radius:9999px !important; }}
.editorial-overlay > .frame.editorial-grid {{ display:grid; grid-template-columns:minmax(0,2fr) minmax(0,1fr); gap:clamp(24px,5vw,72px); max-width:1200px; margin:clamp(20px,6vh,70px) auto; }}
.editorial-grid > .frame {{ display:flex; flex-direction:column; align-items:flex-start; gap:8px; }}
.editorial-grid .editorial-destination {{ font-size:clamp(36px,6vw,72px) !important; line-height:1.08 !important; text-decoration:none; }}
.editorial-meta a {{ min-height:44px; display:inline-flex; align-items:center; }}
.editorial-destination:hover {{ text-decoration:underline; }}
@keyframes editorial-enter {{ from {{ opacity:0; }} to {{ opacity:1; }} }}
@media(max-width:680px) {{ .editorial-overlay > .frame.editorial-grid {{ grid-template-columns:1fr; }} }}
@media(prefers-reduced-motion:reduce) {{ .editorial-top > .editorial-overlay[open] {{ animation:none; }} }}
.frame.mega-navbar {{ display:flex; flex-flow:row wrap; align-items:center; gap:clamp(8px,3vw,32px); height:auto; min-height:70px; padding:0 clamp(12px,3vw,32px); z-index:22; }}
.mega-navbar > .mega-brand {{ margin-inline-end:auto; }}
.mega-navbar > a.text {{ flex:0 0 auto; width:auto; min-height:44px; display:inline-flex; align-items:center; text-decoration:none; }}
.mega-navbar > .nav-disclosure {{ position:static; }}
.mega-navbar .nav-disclosure > .mega-panel {{ position:absolute; inset:100% 0 auto; display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:24px; width:100%; height:auto; max-height:70vh; overflow:auto; padding:24px clamp(12px,3vw,32px); box-shadow:0 16px 32px #00000014; }}
.mega-navbar .nav-disclosure:not([open]) > .mega-panel {{ display:none; }}
.mega-panel > .frame {{ display:flex; flex-direction:column; gap:4px; min-width:0; min-height:0; }}
.mega-panel .mega-featured {{ padding:16px; }}
.mega-panel .mega-item {{ display:flex; align-items:center; min-height:44px; text-decoration:none; }}
.mega-panel .mega-item:hover {{ text-decoration:underline; }}
@media(max-width:767px) {{
  .frame.mega-navbar {{ position:relative; inset:auto; flex-direction:row; }}
  .mega-navbar .nav-disclosure > .mega-panel {{ grid-template-columns:1fr; gap:16px; }}
}}
.frame.dropdown-navbar {{ display:flex; flex-flow:row wrap; align-items:center; gap:clamp(6px,2vw,28px); height:auto; min-height:68px; padding:0 clamp(10px,3vw,32px); z-index:22; }}
.dropdown-navbar > .dropdown-brand {{ margin-inline-end:auto; }}
.dropdown-navbar > a.text {{ flex:0 0 auto; width:auto; min-height:44px; display:inline-flex; align-items:center; text-decoration:none; }}
.nav-disclosure {{ position:relative; }}
.nav-disclosure > summary {{ display:flex; align-items:center; gap:6px; min-height:44px; list-style:none; cursor:pointer; }}
.nav-disclosure > summary::-webkit-details-marker {{ display:none; }}
.nav-disclosure > summary::after {{ content:""; width:6px; height:6px; border:solid currentColor; border-width:0 1.5px 1.5px 0; transform:translateY(-2px) rotate(45deg); }}
.nav-disclosure[open] > summary::after {{ transform:translateY(2px) rotate(225deg); }}
.nav-disclosure > .dropdown-panel {{ position:absolute; inset:100% auto auto 0; display:block; width:min(216px,85vw); height:auto; margin:8px 0 0; padding:8px; list-style:none; background:#fff; box-shadow:0 10px 25px #00000014; }}
.nav-disclosure:not([open]) > .dropdown-panel {{ display:none; }}
.dropdown-panel .dropdown-item {{ position:static; display:flex; align-items:center; width:auto; min-height:44px; padding:0 12px; border-radius:6px !important; text-decoration:none; }}
.dropdown-panel .dropdown-item:hover,.dropdown-panel .dropdown-item:focus-visible {{ background:#f3f4f6; }}
@media(max-width:680px) {{
  .frame.dropdown-navbar {{ flex-direction:row; }}
  .nav-disclosure {{ position:static; }}
  .nav-disclosure > .dropdown-panel {{ position:absolute; inset:100% 8px auto auto; }}
  .frame.dropdown-navbar {{ position:relative; inset:auto; }}
}}
.frame.trigger-bar {{ position:fixed; inset:0 0 auto; z-index:100; display:flex; flex-flow:row nowrap; justify-content:space-between; align-items:center; min-height:80px; height:80px; width:100%; padding:0 clamp(16px,4vw,40px); background:transparent; pointer-events:none; }}
.trigger-bar > .text {{ min-height:44px; flex:0 0 auto; pointer-events:auto; display:inline-flex; align-items:center; gap:12px; }}
.trigger-brand {{ text-decoration:none; letter-spacing:.08em; }}
.trigger-button {{ border:0; text-transform:uppercase; letter-spacing:.08em; cursor:pointer; }}
.trigger-lines {{ width:24px; height:8px; border-block:2px solid currentColor; }}
.trigger-overlay {{ position:fixed; inset:0; width:100%; height:100%; max-width:none; max-height:none; margin:0; padding:clamp(24px,6vw,88px); border:0; background:#0f172a; color:#f8fafc; pointer-events:auto; overflow:auto; }}
.trigger-overlay::backdrop {{ background:#0f172a; }}
.trigger-overlay form {{ display:flex; justify-content:flex-end; }}
.trigger-overlay form button {{ background:transparent; color:inherit; border:1px solid #94a3b8; border-radius:9999px; padding:0 16px; cursor:pointer; }}
.trigger-overlay nav {{ display:grid; justify-items:start; gap:8px; margin-block:clamp(24px,7vh,80px); }}
.trigger-overlay a {{ color:inherit; text-decoration:none; font-size:clamp(36px,9vw,112px); line-height:1.05; }}
.trigger-overlay a:hover {{ text-decoration:underline; }}
.frame.promo-header {{ --promo-height:36px; position:sticky; top:calc(-1 * var(--promo-height)); left:calc(var(--sx)*100%); z-index:21; width:calc(var(--sw)*100%); height:auto; min-height:0; display:block; padding:0; }}
.frame.promo-header.promo-dismissed {{ --promo-height:0px; }}
.promo-header > .frame.promo-strip {{ position:relative; display:flex; flex-flow:row wrap; align-items:center; justify-content:center; min-height:var(--promo-height); gap:4px 8px; padding:0 48px; }}
.promo-header > .promo-strip[hidden] {{ display:none; }}
.promo-header .promo-strip > .text {{ flex:0 0 auto; min-height:0; }}
.promo-header .promo-strip > a {{ text-decoration:underline; }}
.promo-header .promo-strip > button.promo-dismiss {{ position:absolute; top:50%; right:4px; transform:translateY(-50%); width:32px; min-height:32px; padding:0; border:0; background:transparent; cursor:pointer; }}
.promo-header > .frame.promo-main {{ display:flex; flex-flow:row wrap; align-items:center; justify-content:center; gap:clamp(8px,2vw,28px); min-height:68px; padding:0 32px; border-bottom:1px solid #e5e7eb; }}
.promo-header .promo-main > a {{ display:inline-flex; align-items:center; min-height:44px; flex:0 0 auto; text-decoration:none; white-space:nowrap; }}
.promo-main .promo-brand {{ margin-inline-end:auto; }}
.promo-main .promo-cart {{ margin-inline-start:auto; }}
.promo-main a:hover {{ text-decoration:underline; }}
@media(max-width:680px) {{
 .frame.promo-header:not(.promo-dismissed) {{ --promo-height:48px; }}
 .frame.promo-header {{ width:100%; left:auto; }}
 .promo-header > .frame.promo-main {{ padding-inline:12px; }}
}}
.frame.double-navbar {{ --utility-height:60px; position:sticky; top:calc(-1 * var(--utility-height)); left:calc(var(--sx)*100%); z-index:20; width:calc(var(--sw)*100%); height:auto; min-height:0; display:block; padding:0; background:#fff; }}
.double-navbar > .frame.double-top {{ height:var(--utility-height); min-height:0; display:grid; grid-template-columns:auto minmax(0,1fr) auto auto; align-items:center; gap:clamp(8px,2vw,24px); padding:0 32px; border-bottom:1px solid #e5e7eb; }}
.double-navbar > .frame.double-bottom {{ min-height:44px; display:flex; flex-flow:row nowrap; align-items:center; gap:28px; padding:0 32px; overflow-x:auto; scrollbar-width:thin; }}
.double-navbar a {{ display:inline-flex; align-items:center; min-height:44px; text-decoration:none; white-space:nowrap; }}
.double-navbar a:hover {{ text-decoration:underline; }}
.double-navbar input {{ width:100%; min-height:44px; }}
.double-navbar .double-top > .text {{ min-width:0; }}
.double-navbar .double-bottom > .text {{ flex:0 0 auto; }}
@media(max-width:680px) {{
 .frame.double-navbar {{ --utility-height:104px; width:100%; left:auto; }}
 .double-navbar > .frame.double-top {{ grid-template-columns:minmax(0,1fr) auto auto; grid-template-rows:44px 44px; gap:4px 12px; padding:4px 12px; }}
 .double-navbar .double-top > div.text {{ grid-column:1/-1; grid-row:2; }}
 .double-navbar > .frame.double-bottom {{ gap:14px; padding-inline:12px; }}
}}
.frame.floating-pill-nav {{ position:fixed; inset: max(20px, env(safe-area-inset-top)) auto auto 50%; translate:-50% 0; z-index:1000; display:flex; flex-flow:row wrap; align-items:center; justify-content:center; width:max-content; height:auto; max-width:90vw; gap:clamp(4px,2vw,24px); padding:9px clamp(8px,2vw,20px); background:#fff; border:1px solid #00000014 !important; border-radius:9999px !important; box-shadow:0 8px 24px #00000014 !important; }}
@supports (backdrop-filter:blur(12px)) or (-webkit-backdrop-filter:blur(12px)) {{
  .frame.floating-pill-nav {{ background:rgb(255 255 255 / 80%); backdrop-filter:blur(12px); -webkit-backdrop-filter:blur(12px); }}
}}
.frame.floating-pill-nav .text {{ flex:0 0 auto; display:inline-flex; align-items:center; justify-content:center; min-height:44px; padding:0 8px; text-decoration:none; }}
.frame.floating-pill-nav .pill-action {{ padding-inline:14px; }}
.floating-pill-nav .pill-link:hover {{ background:#e2e8f0; }}
@media(max-width:440px) {{ .frame.floating-pill-nav {{ gap:2px; }} }}
.template-node.text {{ background: var(--ui-fill, transparent); }}
.frame.template-node > .template-node {{ min-height:0; flex:1 1 0; }}
.frame.template-node > .template-node.text {{ min-height:2em; }}
.frame.template-node > details.template-node {{ display:block; }}
.template-node button, button.template-node {{ min-height:44px; cursor:pointer; }}
.template-node :is(input[type=text],input[type=email],input[type=search],input[type=date],input[type=file],textarea,select) {{ width:100%; min-height:44px; border:1px solid #64748b; border-radius:8px; padding:8px; font:inherit; }}
.template-node :focus-visible, .template-node:focus-visible {{outline:2px solid #1d4ed8;outline-offset:2px;}}
.template-node table {{ width:100%; border-collapse:collapse; }}
.template-node :is(th,td) {{ padding:8px; text-align:left; border-bottom:1px solid #e2e8f0; }}
.template-node.frame ul {{ padding-inline-start:24px; }}
.template-node.frame > summary {{ cursor:pointer; }}
.frame {{ display:var(--desktop-display); flex-wrap:wrap; flex-direction:var(--desktop-direction); grid-template-columns:var(--desktop-tracks); align-content:start; padding:var(--pad); gap:var(--gap); }}
.frame > .object {{ position:relative; inset:auto; width:auto; height:auto; min-width:0; min-height:max(4px,calc(var(--sh)*{height}px)); flex:1 1 min(100%, 120px); }}
.frame > .text {{ overflow:visible; }}
.icon, .path, .curve {{ background: transparent; }}
.icon svg, .path svg, .curve svg, .polygon svg, .star svg {{ display:block; width:100%; height:100%; overflow:visible; }}
@keyframes object-motion {{ from {{ transform:var(--base); opacity:1; }} to {{ transform:var(--base) var(--end); opacity:var(--end-opacity); }} }}
@keyframes preset-fade {{ from {{ opacity:0; }} to {{ opacity:1; }} }}
@keyframes preset-slide {{ from {{ opacity:0; transform:var(--base) translateY(24px); }} to {{ opacity:1; transform:var(--base); }} }}
@keyframes preset-pulse {{ 50% {{ transform:var(--base) scale(1.12); }} }}
@media (prefers-reduced-motion: reduce) {{ .object {{ animation:none !important; }} }}
@media (max-width: 767px) {{
  .page {{ display: grid; gap: var(--section-gap); padding: var(--gutter); max-width: var(--container-max); aspect-ratio: auto; }}
  .frame {{ display:var(--mobile-display); flex-direction:var(--mobile-direction); grid-template-columns:var(--mobile-tracks); }}
  .frame > .object, .frame.template-node > .template-node {{ flex-basis:auto; }}
  .object {{ position: static; width: 100%; height: auto; min-height: max(4px, calc(var(--sh) * {height}px)); }}
}}
{canvas_css}
{behaviour_css}
{handoff_css}
.prototype-hidden {{display:none!important}}
.prototype-overlay {{z-index:500!important}}
[data-prototype] > video {{display:block;width:100%;height:100%;object-fit:contain}}
</style>
{canvas_open}<{page_tag} class="{page_class}"{viewport_attr} aria-label="{title}">{''.join(parts)}</{page_tag}>{canvas_close}
{canvas_script}
{behaviour_script}
{handoff_script}
{navigation_script}
{dropdown_script}
{editorial_script}
{command_script}
{workspace_script}
{mini_script}
{hover_script}
{dual_script}
{drill_script}
{facet_script}
{offcanvas_script}
{kit_script}{curve_script}
{toc_script}
{subnav_script}
</html>'''
