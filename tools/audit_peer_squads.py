"""Read-only squad identity/reference audit using native production parsers (v100).
No save changes or automatic cleanup. Main-save trailer is explicitly unparsed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def audit(save, output):
    save = Path(save).resolve()
    output = Path(output).resolve()
    if output == save or save in output.parents:
        raise ValueError('Output must be outside the save folder')
    files = [save / 'quick.save', *sorted((save / 'platoon').glob('*.platoon'))]
    if len(files) < 2 or not all(p.is_file() for p in files):
        raise ValueError('A quick.save and at least one platoon file are required')
    before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    build = ROOT / 'build/validation'
    build.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='peer-audit-', dir=build) as tmp:
        temp = Path(tmp)
        (temp/'paths.txt').write_text('\n'.join(str(p) for p in files)+'\n', encoding='utf-8')
        (temp/'compile.bat').write_text('@echo off\ncall "%SW_TEST_REPO%\\tools\\vc2010-env.bat" || exit /b 1\n'
            'cl /nologo /O2 /EHsc /MD /I"%SW_TEST_REPO%\\src\\common" "%SW_TEST_REPO%\\tools\\peer_squad_audit.cpp" "%SW_TEST_REPO%\\src\\common\\fileprobe.cpp" "%SW_TEST_REPO%\\src\\common\\storemeta.cpp" "%SW_TEST_REPO%\\src\\coop-plugin\\u8file.cpp" /Feaudit.exe /link shell32.lib\n', encoding='ascii')
        compiled = subprocess.run(['cmd','/d','/c','compile.bat'],cwd=temp,
            env=dict(os.environ,SW_TEST_REPO=str(ROOT)),capture_output=True,text=True)
        if compiled.returncode:
            raise RuntimeError(compiled.stdout+compiled.stderr)
        result = subprocess.run([str(temp/'audit.exe'),str(temp/'paths.txt')],cwd=temp,capture_output=True,text=True)
        if result.returncode:
            raise RuntimeError('Native parser refused input (exit %d): %s' % (result.returncode,result.stdout))
        rows = [json.loads(line) for line in result.stdout.splitlines()]
    after = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if before != after:
        raise RuntimeError('Save changed during the read; no stable conclusion')
    for row in rows:
        row['path'] = str(Path(row['path']).relative_to(save))
        row['sha256'] = before[str(save / row['path'])]
    main = rows[0]
    referenced = set(main['squadReferences'])
    not_referenced = [r for r in rows[1:] if Path(r['path']).stem not in referenced]
    report = {'save': str(save),'unchanged':True,'files':rows,
        'mainRecordReferencedSquads':sorted(referenced),
        'notReferencedByMainRecords':[r['path'] for r in not_referenced],
        'notReferencedBytes':sum(r['bytes'] for r in not_referenced),
        'mainTrailerBytesNotInterpreted':main['bytes']-main['parsedBytes'],
        'limitation':'File references are evidence, not live engine membership. No deletion is safe based on this report alone.'}
    output = Path(output).resolve()
    if output == save or save in output.parents:
        raise ValueError('Output must be outside the save folder')
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    r=audit(args.save,args.output)
    print('PASS read-only audit: %d files; %d not referenced by main records (%d bytes); main trailer unparsed: %d bytes' %
        (len(r['files']),len(r['notReferencedByMainRecords']),r['notReferencedBytes'],r['mainTrailerBytesNotInterpreted']))
