from pathlib import Path
import json
allcards=sorted(Path('collection/data').glob('*.json'))
print('Verified card records available:',len(allcards),flush=True)
Path('.collection/progress.json').write_text(json.dumps({'count':len(allcards)}))
