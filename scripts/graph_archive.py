import hashlib
import io
import pickle
import struct
import sys
import zlib
from pathlib import PurePosixPath

SIZE = 4294924993
MD5 = '2fa9bc769b20d844af71b852a86cf735'


class Reader:
    def __init__(self, chunks):
        self.chunks = iter(chunks)
        self.buf = memoryview(b'')
        self.pos = 0
        self.md = hashlib.md5()
        self.sha = hashlib.sha256()

    def take(self, count):
        if not self.buf:
            chunk = next(self.chunks,b'')
            self.md.update(chunk)
            self.sha.update(chunk)
            self.buf = memoryview(chunk)
        data = self.buf[:count]
        self.buf = self.buf[len(data):]
        self.pos += len(data)
        return data

    def read(self, count):
        out = bytearray()
        while len(out)<count:
            part = self.take(count-len(out))
            if not part:
                raise EOFError(f'Short header/descriptor at {self.pos}')
            out.extend(part)
        return bytes(out)

    def unread(self, data):
        if data:
            self.buf = memoryview(data + bytes(self.buf))
            self.pos -= len(data)


class GraphLoader(pickle.Unpickler):
    allowed = {
        'networkx.classes.graph':{'Graph'}, 'networkx.classes.digraph':{'DiGraph'},
        'networkx.classes.coreviews':{'AdjacencyView','AtlasView'},
        'networkx.classes.reportviews':{'NodeView','EdgeView','DegreeView','OutEdgeView','InEdgeView','DiDegreeView','InDegreeView','OutDegreeView'},
        'shapely.geometry.polygon':{'Polygon'}, 'shapely.geometry.point':{'Point'},
        'shapely.geometry.multipolygon':{'MultiPolygon'}, 'shapely.io':{'from_wkb'},
        'numpy':{'dtype','ndarray'}, 'numpy.core.multiarray':{'scalar','_reconstruct'},
        'numpy._core.multiarray':{'scalar','_reconstruct'},
        'numpy.core.numeric':{'_frombuffer'}, 'numpy._core.numeric':{'_frombuffer'},
        'collections':{'OrderedDict','defaultdict'},'builtins':{'set','frozenset','dict','list','int','float'},
    }
    def find_class(self, module, name):
        if name not in self.allowed.get(module,()):
            raise ValueError(f'Unrecognized pickle class {module}.{name}')
        return super().find_class(module,name)


def graphs(raw):
    raw.seek(0)
    graph = GraphLoader(raw).load()
    extra = GraphLoader(raw).load() if raw.tell()<raw.getbuffer().nbytes else None
    if raw.tell()!=raw.getbuffer().nbytes:
        raise ValueError('Additional pickle bytes')
    return graph,extra


def entries(reader):
    index = 0
    while reader.pos < SIZE:
        start = reader.pos
        sig,ver,flags,method,_,_,crc,cs,us,n,e = struct.unpack('<4sHHHHHIIIHH',reader.read(30))
        if sig != b'PK\x03\x04':
            raise ValueError((start,sig))
        path = reader.read(n).decode('utf8' if flags & 2048 else 'cp437')
        reader.read(e)
        offset = reader.pos
        row = dict(index=index,path=path,local_header_offset=start,payload_offset=offset,
                   status='complete',compressed_bytes=0,uncompressed_bytes=0,crc32=None)
        index += 1
        raw, comp = io.BytesIO(),io.BytesIO()
        if method == 0 and path.endswith('/') and cs == us == 0:
            yield row,raw,comp
            continue
        if method != 8:
            raise ValueError((path,method))
        dec = zlib.decompressobj(-15)
        checksum = 0
        while not dec.eof:
            buf = reader.take(128*1024)
            if not buf:
                row['status'] = 'truncated_at_4gib_eof'
                break
            payload = dec.decompress(buf)
            checksum = zlib.crc32(payload,checksum)
            raw.write(payload)
            used = len(buf)-len(dec.unused_data)
            comp.write(buf[:used])
            reader.unread(dec.unused_data)
            if raw.tell()>220_000_000 or comp.tell()>60_000_000:
                raise MemoryError('Entry exceeds bounded graph buffer')
        row.update(compressed_bytes=comp.tell(),uncompressed_bytes=raw.tell(),crc32=f'{checksum:08x}')
        if dec.eof:
            if flags & 8:
                head = reader.read(4)
                crc, = struct.unpack('<I',reader.read(4) if head==b'PK\x07\x08' else head)
                cs,us = struct.unpack('<QQ' if ver>=45 else '<II',reader.read(16 if ver>=45 else 8))
            if (crc,cs,us)!=(checksum,comp.tell(),raw.tell()):
                raise ValueError(f'Descriptor mismatch: {path}')
        yield row,raw,comp


