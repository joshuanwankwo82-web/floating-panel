"""Fetch Google Material Symbols as SVG and install Google Fonts on demand."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot, QStandardPaths, Qt
from PySide6.QtGui import QFontDatabase
from asset_format import geometry_path, sanitize
from google_assets import ASSETS, font_catalog, font_css_url, font_variant, normalize_symbol, symbol_source_url, symbol_url, template_symbols, ttf_url


class _SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        old,new=urlsplit(req.full_url),urlsplit(newurl)
        if new.scheme!='https' or new.netloc!=old.netloc:
            raise ValueError('Unexpected Google asset redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


class _Download(QRunnable):
    def __init__(self,url,limit,callback,finished):
        super().__init__()
        self.url,self.limit,self.callback,self.finished=url,limit,callback,finished

    def run(self):
        try:
            opener=build_opener(_SameHostRedirect())
            with opener.open(Request(self.url,headers={'User-Agent':'Python Google Assets Desktop'}),timeout=10) as reply:
                raw=reply.read(self.limit+1)
            if len(raw)>self.limit:raise ValueError('Download exceeds the size limit.')
            result=(raw,'')
        except (OSError,ValueError) as exc:
            result=(None,str(exc))
        try:self.finished.emit(self.callback,*result)
        except RuntimeError:pass  # The application closed during the download.


class AssetController(QObject):
    fetched = Signal(str, str)
    symbolPreview = Signal(str,str)
    fontReady = Signal(str, str)  # Google family, error (empty on success)
    fontVariantReady = Signal(str,int,bool,str)
    _download_finished = Signal(object,object,str)

    def __init__(self):
        super().__init__()
        self._download_finished.connect(self._complete_request,Qt.ConnectionType.QueuedConnection)
        self.symbols=json.loads((ASSETS/'material-symbol-names.json').read_text(encoding='utf-8'))
        self.cache=Path(QStandardPaths.writableLocation(QStandardPaths.CacheLocation))/'google-assets'
        self._symbol_pending={}
        self._symbol_failed=set()
        self._preview_pool=QThreadPool(self)
        self._preview_pool.setMaxThreadCount(4)
        self._fonts_loaded=set()
        self._fonts_pending=set()

    @Slot(str,result=str)
    def geometry(self,name):
        return template_symbols().get(name,'')

    @Slot(result=str)
    def symbolNames(self):
        featured=[n for n in ("search","home","menu","settings","favorite","star","add","close","arrow_forward","check","person","mail","download","visibility","notifications","rocket_launch") if n in self.symbols]
        return json.dumps(featured+[n for n in self.symbols if n not in featured])

    @Slot(result=str)
    def fontNames(self):
        return json.dumps(sorted(font_catalog(),key=str.casefold))

    @Slot(str,result=str)
    def fontStyles(self,family):
        return json.dumps([[int(v.rstrip('i')),v.endswith('i')] for v in font_catalog().get(family,[])])

    @Slot(str,int,bool,result=bool)
    def fontLoaded(self,family,weight,italic):
        try:return (family,*font_variant(family,weight,italic)) in self._fonts_loaded
        except ValueError:return False

    @Slot()
    def preload(self):
        for family in ('Roboto','Open Sans','Montserrat','Inter'):
            self.previewFont(family,400,False)
        for name in json.loads(self.symbolNames())[:12]:self.previewSymbol(name)

    @Slot(str,int,bool)
    def previewFont(self,family,weight,italic):
        self._fetch_font(family,weight,italic,True)

    @Slot(str,result=str)
    def filledPath(self, geometry):
        if 'currentColor' not in geometry: return ''
        try: return self._filled_path(geometry)
        except (ValueError, SyntaxError): return ''

    @staticmethod
    @lru_cache(maxsize=256)
    def _filled_path(geometry): return geometry_path(geometry,filled_only=True)

    @Slot(str,result=str)
    def path(self, geometry):
        try: return self._path(geometry)
        except (ValueError, SyntaxError): return ''

    @staticmethod
    @lru_cache(maxsize=256)
    def _path(geometry): return geometry_path(geometry,stroked_only=True)

    @Slot(str,result=str)
    def editableContours(self, geometry):
        from icon_vectors import contours
        try: return json.dumps(contours(geometry))
        except (ValueError, SyntaxError, IndexError, AssertionError, ZeroDivisionError): return '[]'

    @Slot(object,object,str)
    def _complete_request(self,callback,data,error):
        callback(data,error)

    def _request(self,url,limit,callback,preview=False):
        (self._preview_pool if preview else QThreadPool.globalInstance()).start(_Download(url,limit,callback,self._download_finished))

    @Slot(str)
    def fetch(self,name):
        self._fetch_symbol(name,False)

    @Slot(str)
    def previewSymbol(self,name):
        self._fetch_symbol(name,True)

    def _fetch_symbol(self,name,preview):
        name=name.strip().lower().replace('-','_').replace(' ','_')
        try: url=symbol_url(name)
        except ValueError:
            self.fetched.emit('','Choose a Material Symbol name.');return
        if len(name)>90:
            self.fetched.emit('','Symbol name is too long.');return
        path=self.cache/(name+'.svgfrag')

        def emit(geo):
            if preview:self.symbolPreview.emit(name,geo)
            else:self.fetched.emit(json.dumps(dict(name=name,geometry=geo)), '')
        if path.is_file():
            try:emit(sanitize('<svg>'+path.read_text(encoding='utf-8')+'</svg>'));return
            except (OSError,ValueError,SyntaxError):pass
        if name in template_symbols():emit(template_symbols()[name]);return

        if preview and name in self._symbol_failed:return
        if name in self._symbol_pending:
            self._symbol_pending[name].add(preview);return
        self._symbol_pending[name]={preview}

        def receive(raw,error):
            consumers=self._symbol_pending.pop(name)
            geo=''
            if not error:
                try:geo=normalize_symbol(raw.decode('utf-8'))
                except (ValueError,SyntaxError,AssertionError,IndexError,ZeroDivisionError):
                    error='Google returned an unsupported symbol.'
            if geo:
                try:
                    path.parent.mkdir(parents=True,exist_ok=True)
                    path.write_text(geo,encoding='utf-8')
                except OSError:pass
            else:self._symbol_failed.add(name)
            if True in consumers and geo:self.symbolPreview.emit(name,geo)
            if False in consumers:
                self.fetched.emit(json.dumps(dict(name=name,geometry=geo)) if geo else '',
                                  '' if geo else f'Could not fetch {name}: {error}')
        self._request(url,32000,lambda data,error: self._request(symbol_source_url(name),32000,receive,preview) if error else receive(data,error),preview)

    @Slot(str,int,bool)
    def fetchFont(self,family,weight,italic):
        self._fetch_font(family,weight,italic,False)

    def _fetch_font(self,family,weight,italic,preview):
        try:
            weight,italic=font_variant(family,weight,italic)
            url=font_css_url(family,weight,italic)
        except ValueError:
            self.fontReady.emit(family,'Choose a family from Google Fonts.');return
        key=(family,weight,italic)
        if key in self._fonts_loaded:
            self.fontVariantReady.emit(family,weight,italic,'')
            self.fontReady.emit(family,'');return
        if key in self._fonts_pending:return
        self._fonts_pending.add(key)
        cache=self.cache/'fonts'/(hashlib.sha256(repr(key).encode()).hexdigest()+'.font')

        def complete(error=''):
            self._fonts_pending.discard(key)
            if not error:self._fonts_loaded.add(key)
            self.fontVariantReady.emit(family,weight,italic,error)
            self.fontReady.emit(family,error)

        def load(data):
            return len(data)>=12 and data[:4] in (b'\0\1\0\0',b'OTTO',b'ttcf') and QFontDatabase.addApplicationFontFromData(data)>=0

        if cache.is_file():
            try:
                if load(cache.read_bytes()):complete();return
            except OSError:pass

        def receive_font(data,error):
            if error or not data or not load(data):
                complete(error or 'Qt could not load the downloaded font.');return
            try:
                cache.parent.mkdir(parents=True,exist_ok=True)
                cache.write_bytes(data)
            except OSError:pass
            complete()

        def receive_css(data,error):
            if error:complete(error);return
            try: src=ttf_url(data.decode('utf-8'))
            except (ValueError,UnicodeError) as e:complete(str(e));return
            self._request(src,32_000_000,receive_font,preview)
        self._request(url,128_000,receive_css,preview)
