"""Generate both suites and manifest from a single baseline."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
from build_tests import build
p=argparse.ArgumentParser(); p.add_argument('source',type=Path); a=p.parse_args()
root=Path(__file__).resolve().parent
source=a.source.resolve()
for script,folder in [('build_tests.py','builds'),('build_mutations.py','mutations')]:
    subprocess.run([sys.executable,str(root/script),str(source),'--out',str(root/folder)],check=True)
batches,tests=build(source.read_text(encoding='utf-8-sig'))
manifest={'suite':'V9','baseline':source.name,'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'regression_tests':len(tests),'regression_builds':len(batches),'mutation_builds':len(list((root/'mutations').glob('em-mutation-*.moz'))),'max_regression_lines':max(map(lambda s:len(s.splitlines()),batches)),'external_test_steps':50,'execution_status':'Generated; final regression and mutation execution pending'}
(root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
