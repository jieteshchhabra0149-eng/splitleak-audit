import csv, io, json, random, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'reference'))
import audit

class Parity(unittest.TestCase):
 def check(self, content, text='text', split='split', label='label', valid=True):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'input.csv';p.write_bytes(content if isinstance(content,bytes) else content.encode())
   js=subprocess.run(['node',str(ROOT/'tests/node_cli.cjs'),str(p),text,split,label or ''],capture_output=True,text=True,timeout=20)
   if valid:
    self.assertEqual(js.returncode,0,js.stderr);self.assertEqual(json.loads(js.stdout),audit.audit_csv(p,text,split,label))
    self.assertNotIn('sensitive-marker',js.stdout)
   else:
    self.assertEqual(js.returncode,2);self.assertEqual(js.stdout,'');self.assertNotIn('sensitive-marker',js.stderr)
    with self.assertRaises(audit.AuditError):audit.audit_csv(p,text,split,label)
 def test_frozen_example(self):self.check((ROOT/'reference/example.csv').read_bytes())
 def test_no_labels(self):self.check((ROOT/'reference/example.csv').read_bytes(),label=None)
 def test_empty(self):self.check('text,split,label\n')
 def test_bom_custom_columns(self):self.check('\ufeffmsg,partition,target\r\n"one\r\ntwo",TRAIN,x\r\n"one two",TEST,y', 'msg','partition','target')
 def test_unicode(self):self.check('text,split,label\n"ＳＴＲＡẞＥ\t K",train,yes\nstrasse k,test,no\nΣ,train,a\nς,dev,a\nﬃ,train,k\nffi,test,k\nÅ,train,x\nÅ,dev,x\n')
 def test_quotes_delimiters_and_multiline(self):self.check('text,split,label\r\n"literal, comma and ""quotes""",train,a\r\n"literal, comma and ""quotes""",test,b\r\n"\n",validation,\r\n')
 def test_adversarial_keys(self):self.check('text,split,label\n__proto__,train,constructor\n__proto__,test,__proto__\nconstructor,train,x\nconstructor,dev,x\n')
 def test_limits_exact_field(self):self.check('text,split,label\n'+('😀'*32768)+',train,x\n')
 def test_invalids(self):
  for content in ['text,split,text\nhi,train,x\n','text,split,label\nhi,train,too,much\n','text,split,label\nhi,sensitive-marker,x\n','text,other,label\nhi,train,x\n','text,split,label\n"unclosed,train,x\n','text,split,label\nhi\0,train,x\n','text,split,label\n'+('a'*32769)+',train,x\n','',b'text,split,label\n\xff,train,x\n','text,split,label\n\n','text,split,label\n"hello"bad,train,x\n']:
   with self.subTest(case=str(content)[:40]):self.check(content,valid=False)
 def test_nul_in_header(self):
  # NUL must be rejected even in an unused column or a selected column.
  self.check('text,split,label,unused\0header\nhello,train,a,x\nhello,test,b,y\n',valid=False)
  self.check('text\0,split,label\nhello,train,a\n',valid=False)
  self.check('text,split,label,unused\0header\n',valid=False)
 def test_row_limit(self):self.check('text,split,label\n'+'a,train,x\n'*100001,valid=False)
 def test_byte_limit(self):self.check(b'a'*(16*1024*1024+1),valid=False)
 def test_duplicate_options(self):self.check('text,split,label\na,train,x\n',text='split',valid=False)
 def test_label_state_matrix(self):
  # Exhaust every blank/single/multiple label-set state in all split combinations.
  states=[[''],['A'],['B'],['A','A'],['A','B'],['B','A'],['','A'],['0'],['__proto__']]
  stream=io.StringIO(newline='');w=csv.writer(stream);w.writerow(['text','split','label'])
  import itertools
  for n,combination in enumerate(itertools.product(states,repeat=3)):
   for split,labels in zip(audit.SPLITS,combination):
    for label in labels:w.writerow([f'case {n}',split,label])
  self.check(stream.getvalue())
  self.check(stream.getvalue(),label=None)
 def test_high_cardinality_labels(self):
  # 100,000-row cap; all distinct labels for one shared text.
  stream=io.StringIO(newline='');w=csv.writer(stream);w.writerow(['text','split','label'])
  for i in range(100000):w.writerow(['same text','train' if i<50000 else 'test',f'label-{i}'])
  self.check(stream.getvalue())
 def test_randomized_unicode_csv(self):
  rng=random.Random(812);texts=['ＳＴＲＡẞＥ','strasse','foo, bar','  foo, bar  ','\t\n','hello\r\nworld','Hello world','café','CAFE\u0301','sensitive-marker','ß','ss','\u001c  ','\u0085foo\u2003bar','foo bar','x"y','Σ','ς','ᾀ','ἀι','👋','a\x01b']
  for seed in range(40):
   stream=io.StringIO(newline='');w=csv.writer(stream,lineterminator='\r\n' if seed%2 else '\n');w.writerow(['text','split','label']);
   for i in range(rng.randrange(1,130)):w.writerow([rng.choice(texts),rng.choice(['train','TRAIN',' dev ','validation','test']),rng.choice(['x','y','Y','', ' a  b '])]);
   with self.subTest(seed=seed):self.check(stream.getvalue())

if __name__=='__main__':unittest.main(verbosity=2)
