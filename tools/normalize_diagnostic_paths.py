"""Normalize only known MyGUI/Boost __FILE__ exception labels in unsigned x64 plugin .rdata.
Fixed-size replacements preserve every code byte, address and section layout. Assertions stay enabled.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import struct

HEADERS={'MyGUI_DelegateImplement.h','MyGUI_IObject.h','MyGUI_Any.h','MyGUI_ListBox.h','MyGUI_Enumerator.h'}
PREFIX='src/coop-plugin/third_party/ogre-mygui/include/mygui/'


def normalize(data, root):
    if data[:2]!=b'MZ': raise ValueError('Not a PE image')
    pe=struct.unpack_from('<I',data,0x3c)[0]
    if data[pe:pe+4]!=b'PE\0\0': raise ValueError('Bad PE signature')
    machine,count,_,_,_,optional_size,_=struct.unpack_from('<HHIIIHH',data,pe+4)
    optional=pe+24
    if machine!=0x8664 or struct.unpack_from('<H',data,optional)[0]!=0x20b: raise ValueError('Expected x64 PE32+')
    if struct.unpack_from('<II',data,optional+112+4*8)!=(0,0): raise ValueError('Signed image refused')
    if struct.unpack_from('<I',data,optional+64)[0]!=0: raise ValueError('Nonzero PE checksum refused')
    sections={}
    for i in range(count):
        at=optional+optional_size+i*40
        name=data[at:at+8].split(b'\0')[0].decode('ascii')
        size,offset=struct.unpack_from('<II',data,at+16)
        if offset+size>len(data): raise ValueError('Section out of bounds')
        sections[name]=(offset,offset+size)
    if '.text' not in sections or '.rdata' not in sections: raise ValueError('Required sections absent')
    output=bytearray(data);edits=[];lower=data.lower()
    root=str(root).rstrip('/\\')
    variants={root.replace('\\','/').encode(),root.replace('/','\\').encode()}
    positions=set()
    for variant in variants:
        start=0
        while True:
            at=lower.find(variant.lower(),start)
            if at<0:break
            positions.add((at,len(variant)));start=at+len(variant)
    for at,length in sorted(positions):
        end=data.find(b'\0',at)
        lo,hi=sections['.rdata']
        if at<lo or end<at or end>=hi or (at>0 and data[at-1]!=0): raise ValueError('Build path outside a standalone .rdata string')
        relative=data[at+length:end].decode('ascii').replace('\\','/').lstrip('/')
        if not relative.startswith(PREFIX) or relative[len(PREFIX):] not in HEADERS: raise ValueError('Unexpected build-path string; nothing written')
        replacement=relative.encode();capacity=end-at
        if len(replacement)>capacity: raise ValueError('Replacement grows string')
        output[at:end]=replacement+b'\0'*(capacity-len(replacement))
        edits.append(dict(offset=at,bytes=capacity,label=relative))
    # _wassert and some MyGUI diagnostics use UTF-16 __FILE__ labels, including dependency roots.
    root_forward=root.replace('\\','/').lower()+'/'
    boost_labels={'boost/unordered/detail/table.hpp','boost/unordered/detail/buckets.hpp','boost/unordered/detail/unique.hpp'}
    for match in re.finditer(rb'(?:[\x20-\x7e]\x00){8,}',data):
        label=match.group().decode('utf-16le').replace('\\','/')
        relative=None
        if label.lower().startswith(root_forward):
            relative=label[len(root_forward):]
            if not relative.startswith(PREFIX) or relative[len(PREFIX):] not in HEADERS: raise ValueError('Unexpected wide build-path string; nothing written')
        elif re.match(r'^[A-Za-z]:/',label) and '/boost/unordered/detail/' in label:
            relative='boost/unordered/detail/'+label.rsplit('/',1)[1]
            if relative not in boost_labels: raise ValueError('Unexpected Boost diagnostic label; nothing written')
        if relative is None: continue
        at,end=match.span();lo,hi=sections['.rdata']
        if at%2 or at<lo or end+2>hi or data[end:end+2]!=b'\0\0' or data[at-2:at]!=b'\0\0': raise ValueError('Wide diagnostic outside standalone .rdata string')
        replacement=relative.encode('utf-16le');capacity=end-at
        output[at:end]=replacement+b'\0'*(capacity-len(replacement))
        edits.append(dict(offset=at,bytes=capacity,label=relative,encoding='utf-16le'))
    result=bytes(output)
    for name,(lo,hi) in sections.items():
        if name!='.rdata' and result[lo:hi]!=data[lo:hi]: raise ValueError('Non-diagnostic section changed')
    if len(result)!=len(data): raise ValueError('Image size changed')
    changed={i for i,(a,b) in enumerate(zip(data,result)) if a!=b}
    allowed=set(i for edit in edits for i in range(edit['offset'],edit['offset']+edit['bytes']))
    if not changed<=allowed: raise ValueError('Unexpected image change')
    lo,hi=sections['.text'];digest=lambda b:hashlib.sha256(b).hexdigest()
    return result,dict(edits=edits,sha256_before=digest(data),sha256_after=digest(result),text_sha256=digest(data[lo:hi]),executable_code_unchanged=True,image_size_unchanged=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    try:
        original=args.binary.read_bytes();result,report=normalize(original,args.root)
        if args.write and result!=original: args.binary.write_bytes(result)
        print(json.dumps(report,indent=2))
    except (OSError,ValueError,struct.error) as error:
        parser.exit(1,'Diagnostic path normalization failed: '+str(error)+'\n')


if __name__=='__main__': main()
