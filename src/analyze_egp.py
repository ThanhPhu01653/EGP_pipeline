#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""EGP analyzer v2.1. Python 3.10+, KHONG can pip, chay offline.

CHAY TIEP NEU V2 DANG DUNG O 37b (Ctrl+C truoc, giu SQLite):
  py analyze_egp.py --resume "ket_qua_v2"
  Neu lan truoc co --contracts/--organizations thi them lai cac tham so do.

CHAY TREN FILE THIET BI (khong can 2 nguon phu):
  py analyze_egp.py "D:\data\egp_raw.jsonl" --out ket_qua_v2

NEU DA CRAWL THEM:
  py analyze_egp.py "D:\data\egp_raw.jsonl" --out ket_qua_3nguon --contracts "D:\data\contracts.jsonl" --organizations "D:\data\organizations.jsonl"

--limit 20000 : chay thu dau file (khong phai mau ngau nhien).
--price-mode bid-only : chi donGiaDuThau; mac dinh fallback bo sung donGia.
--confirm-price-equivalence : CHI dung khi da xac minh hai field cung nghia.
--contracts-status CODE : CHI sau khi da xac minh ma trang thai ban ghi con hieu luc.
--as-of YYYY-MM-DD : ngay chot danh gia, mac dinh ngay hien tai tai Viet Nam.

V2 giu ca 2 gia goc + price_source; dong co 2 gia mau thuan bi loai khoi
phan tich gia. Fallback la kich ban tham do, khong tu khang dinh cung nghia.
Mo BAO_CAO.html / INSIGHTS.md, gui GOI_GUI_LAI.zip de doc ket qua.
Goi zip co manifest chi ro bang nao day du, bang nao chi trich top.

3 muc so sanh: A = nguyen van chuan hoa nghiem ngat; B = cung model/hang/
don vi/xuat xu/cau hinh nhung khac ten; C = cung model/hang/don vi/xuat xu,
KHAC CAU HINH -> CHI LA UNG VIEN KIEM TRA, KHONG TU GOP SAN PHAM.

Nguon phu: JSONL moi dong la record hoac page.content/content; JSON array
hoac response .json cung duoc. File .json duoc doc mot lan, JSONL streaming.
HOP DONG co nhieu version: bao cao giu lich su, chon ung vien moi nhat theo
contractVersion/version/publicDate; khong tu giai ma status/contractQualityPer.
Thiet bi va hop dong la 2 fact; khong nhan gia tri dong hang theo so hop dong.

Tat ca gia tri tien deu la proxy, chua mac dinh VND/da thanh toan. Thieu ngay
hoan thanh khong tu dong la cham. Khong suy ra nhan qua, gian lan, thong thau.
"""
import argparse
import collections
import csv
import datetime as dt
import gzip
import hashlib
import html
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
import time
import unicodedata
import zipfile

VERSION = '2.1'
ALIASES = {
 'id': ['id'], 'tender': ['maTbmt'],
 'product': ['tenThietBi', 'danhMucHangHoa'], 'category': ['danhMucHangHoa'],
 'unit': ['donViTinh'], 'qty': ['khoiLuongDouble'],
 'price': ['donGiaDuThau'], 'reference_price': ['donGia'],
 'origin': ['xuatXu'], 'model': ['kyMaHieu'], 'brand': ['nhanHieu'],
 'maker': ['hangSanXuat'], 'spec': ['cauHinh'], 'hs': ['maHs'],
 'buyer_id': ['maCdt'], 'buyer_name': ['tenCdtBmt'],
 'supplier_id': ['winningCode'], 'supplier_name': ['winningName'],
 'method': ['bidForm'], 'location': ['diaDiem'],
 'decision_date': ['ngayBanHanhQuyetDinh'], 'publish_date': ['ngayDangTaiKqlcnt'],
 'bidders': ['soNhaThauThamDu'], 'decision': ['soQuyetDinh'],
 'currency': ['currency', 'currencyCode', 'loaiTien'],
 'budget': [], 'award': [], 'raw_type': ['chungLoai']
}
TEXT_FIELDS = ['tender','product','category','unit','origin','model','brand','maker',
               'spec','hs','buyer_id','buyer_name','supplier_id','supplier_name',
               'method','decision','currency']
NUM_FIELDS = ['qty','price','reference_price','bidders','budget','award']
COLS = ['line_no','record_key','raw_hash'] + TEXT_FIELDS + NUM_FIELDS + [
 'decision_date','publish_date','month','quarter','year','province','buyer',
 'supplier','supplier_members','product_key','peer_key','value_proxy','lag_days',
 'bid_price','price_source','price_family','country','country_status','model_clean',
 'maker_clean','unit_clean','review_key','candidate_key','model_flag','raw_type']


def norm(x):
    if x is None:
        return ''
    if isinstance(x, (dict, list)):
        x = json.dumps(x, ensure_ascii=False, sort_keys=True)
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', str(x))).strip().casefold()


def keynorm(x):
    return re.sub(r'[^a-z0-9]', '', str(x).lower())


def digest(x):
    return hashlib.sha256(x.encode('utf-8')).hexdigest()


def unpack(x):
    if isinstance(x, str) and x.strip().startswith(('[','{')):
        try:
            return json.loads(x)
        except (ValueError, TypeError):
            pass
    return x


def members(x):
    x = unpack(x)
    if x is None or x == '':
        return []
    seq = x if isinstance(x, list) else [x]
    return sorted(set(norm(v) for v in seq if norm(v)))


def flatten(obj, prefix=''):
    result = {}
    for k,v in obj.items():
        p = f'{prefix}.{k}' if prefix else str(k)
        if isinstance(v, dict):
            result.update(flatten(v, p))
        else:
            result[p] = v
    return result


def number(x, mode):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (float, int)):
        v = float(x)
    elif isinstance(x, str):
        s = x.strip().replace('\u00a0','')
        if not s:
            return None
        if mode == 'vn':
            if not re.fullmatch(r'[+-]?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?', s):
                return None
            s = s.replace('.','').replace(',','.')
        elif mode == 'en':
            if not re.fullmatch(r'[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?', s):
                return None
            s = s.replace(',','')
        elif not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', s):
            return None
        try:
            v = float(s)
        except ValueError:
            return None
    else:
        return None
    return v if math.isfinite(v) else None


def dateval(x):
    if not isinstance(x, str) or not x.strip():
        return None
    s = x.strip()
    try:
        # ISO co timezone -> ngay dia phuong Viet Nam; naive -> giu nguyen.
        v = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
        if v.tzinfo:
            v = v.astimezone(dt.timezone(dt.timedelta(hours=7)))
        return v.date().isoformat()
    except ValueError:
        for fmt in ('%d/%m/%Y','%d-%m-%Y'):
            try:
                return dt.datetime.strptime(s, fmt).date().isoformat()
            except ValueError:
                pass
    return None


def province(x):
    x = unpack(x)
    seq = x if isinstance(x, list) else [x]
    names = []
    for v in seq:
        if isinstance(v, dict):
            n = norm(v.get('provName'))
            if n:
                names.append(n)
        elif isinstance(v, str) and v.strip():
            # Khong doan tinh tu dia chi tu do.
            names.append('unparsed:' + norm(v))
    return ' | '.join(sorted(set(names)))


class Analyzer:
    def __init__(self, args):
        self.args = args
        self.out = Path(args.resume or args.out or ('egp_analysis_' + dt.datetime.now().strftime('%Y%m%d_%H%M%S'))).resolve()
        if args.resume and not (self.out/'analysis.sqlite').is_file():
            raise ValueError('Khong tim thay analysis.sqlite trong --resume')
        if self.out.exists() and not args.resume:
            raise ValueError(f'Thu muc da ton tai: {self.out}. Hay chon --out khac de khong ghi de.')
        self.out.mkdir(parents=True,exist_ok=bool(args.resume))
        self.csvdir = self.out / 'tables'
        self.csvdir.mkdir(exist_ok=bool(args.resume))
        self.db = sqlite3.connect(str(self.out / 'analysis.sqlite'))
        self.db.create_function('sqrt_positive', 1, lambda x: math.sqrt(x) if x is not None and x>=0 else None)
        self.db.create_function('ln_positive', 1, lambda x: math.log(x) if x is not None and x>0 else None)
        self.db.execute('PRAGMA cache_size=-65536')
        self.db.execute('PRAGMA temp_store=FILE')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=NORMAL')
        self.aliases = dict(ALIASES)
        if args.config:
            cfg = json.loads(Path(args.config).read_text(encoding='utf-8-sig'))
            unknown = set(cfg) - set(ALIASES)
            if unknown:
                raise ValueError('Field mapping khong hop le: ' + ', '.join(sorted(unknown)))
            self.aliases.update({k: ([v] if isinstance(v,str) else (v or [])) for k,v in cfg.items()})
        self.count = collections.Counter()
        self.profile = {}
        self.mapping = collections.Counter()
        self.parsefail = collections.Counter()
        self.tables = []
        self.findings = []
        self.status = []
        types = {k:'REAL' for k in NUM_FIELDS + ['value_proxy','lag_days','bid_price']}
        types.update({k:'INTEGER' for k in ['line_no','supplier_members','year']})
        if args.resume:
            return
        self.db.execute('CREATE TABLE rows (' + ','.join(f'"{k}" {types.get(k,"TEXT")}' for k in COLS) + ', UNIQUE(record_key))')
        self.db.execute('CREATE TABLE conflicts(record_key TEXT PRIMARY KEY)')

    def get(self, flat, canon, index):
        # Chi khop ten day du/camelCase/snake_case; khong fuzzy guess.
        for alias in self.aliases[canon]:
            k = alias if alias in flat else index.get(keynorm(alias))
            if k is not None and flat[k] is not None and flat[k] != '':
                self.mapping[(canon,k)] += 1
                return flat[k]
        return None

    def normalize(self, obj, lineno):
        obj = obj.get('_source', obj)
        if not isinstance(obj, dict):
            raise ValueError('_source khong phai object')
        flat = flatten(obj)
        for k,v in flat.items():
            if k not in self.profile:
                self.profile[k] = {'present':0,'nonempty':0,'types':collections.Counter(),'examples':[]}
            p = self.profile[k]
            p['present'] += 1
            p['nonempty'] += int(v is not None and v != '' and v != [])
            p['types'][type(v).__name__] += 1
            example = str(v)[:180]
            if len(p['examples']) < 3 and example not in p['examples']:
                p['examples'].append(example)
        index = {keynorm(k):k for k in flat}
        raw = {k:self.get(flat,k,index) for k in self.aliases}
        d = {k:norm(raw[k]) for k in TEXT_FIELDS}
        for k in NUM_FIELDS:
            d[k] = number(raw[k], self.args.number_format)
            if raw[k] not in (None,'') and d[k] is None:
                self.parsefail[k] += 1
        for k in ['decision_date','publish_date']:
            d[k] = dateval(raw[k])
            if raw[k] not in (None,'') and d[k] is None:
                self.parsefail[k] += 1
        ids, names = members(raw['supplier_id']), members(raw['supplier_name'])
        d['supplier_id'], d['supplier_name'] = ' | '.join(ids), ' | '.join(names)
        d['supplier'] = ('id:' + ' | '.join(ids)) if ids else ('name:'+' | '.join(names) if names else '')
        d['supplier_members'] = len(ids) if ids else len(names)
        d['buyer'] = ('id:'+d['buyer_id']) if d['buyer_id'] else ('name:'+d['buyer_name'] if d['buyer_name'] else '')
        day = d['decision_date']
        d['month'] = day[:7] if day else None
        d['year'] = int(day[:4]) if day else None
        d['quarter'] = f'{day[:4]}-Q{(int(day[5:7])-1)//3+1}' if day else None
        d['province'] = province(raw['location'])
        d['lag_days'] = ((dt.date.fromisoformat(d['publish_date'])-dt.date.fromisoformat(day)).days
                         if day and d['publish_date'] else None)
        q,p = d['qty'],d['price']
        d['value_proxy'] = q*p if q is not None and p is not None and q>0 and p>0 and math.isfinite(q*p) else None
        # Required exact attributes; currency is kept in key even when unknown.
        required = ['product','model','maker','unit','origin','spec']
        ready = all(d[k] and d[k] not in ('không rõ','khong ro','n/a','na','-','0') for k in required)
        d['product_key'] = digest(json.dumps([d[k] for k in required]+[d['currency']],ensure_ascii=False)) if ready else None
        d['peer_key'] = (d['product_key']+'|'+d['quarter']) if ready and d['quarter'] else None
        d['raw_hash'] = digest(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')))
        rid = norm(raw['id'])
        d['record_key'] = 'id:'+rid if rid else 'line:'+str(lineno)
        d['line_no'] = lineno
        self.count['missing_id'] += int(not rid)
        self.enrich(d, raw)
        return tuple(d[k] for k in COLS)

    def ingest(self):
        path = Path(self.args.input).resolve()
        opener = gzip.open if path.suffix.lower()=='.gz' else open
        q = 'INSERT INTO rows VALUES ('+','.join('?' for _ in COLS)+')'
        start = time.time()
        with opener(path, 'rt', encoding='utf-8-sig') as src, (self.out/'bad_lines.csv').open('w',encoding='utf-8-sig',newline='') as errfile:
            errors = csv.writer(errfile)
            errors.writerow(['line_no','error'])
            batch = []
            for lineno,line in enumerate(src,1):
                if self.args.limit and lineno>self.args.limit:
                    break
                self.count['physical_lines'] += 1
                if not line.strip():
                    self.count['blank_lines'] += 1
                    continue
                try:
                    obj = json.loads(line, parse_constant=lambda x: None)
                    if not isinstance(obj,dict):
                        raise ValueError('Moi dong can la JSON object')
                    row = self.normalize(obj,lineno)
                    self.count['valid_objects'] += 1
                    batch.append(row)
                except (ValueError, TypeError, OverflowError) as exc:
                    self.count['bad_lines'] += 1
                    errors.writerow([lineno,str(exc)[:250]])
                if len(batch)>=5000:
                    self.insert_batch(q,batch)
                    batch.clear()
                if lineno%50000==0:
                    print(f'  {lineno:,} dong | {time.time()-start:.0f}s', flush=True)
            self.insert_batch(q,batch)
        self.db.commit()
        print('Tao index va kiem tra trung...',flush=True)
        self.db.executescript('''
        CREATE UNIQUE INDEX ix_rows_line_no ON rows(line_no);
        CREATE INDEX ix_rows_candidate_quarter ON rows(candidate_key,quarter);
        CREATE INDEX ix_tender ON rows(tender);
        CREATE INDEX ix_peer ON rows(peer_key);
        CREATE INDEX ix_buyer ON rows(buyer);
        CREATE VIEW clean AS SELECT * FROM rows r
        WHERE NOT EXISTS(SELECT 1 FROM conflicts c WHERE c.record_key=r.record_key);
        ''')
        self.count['conflicting_ids'] = self.scalar('SELECT count(*) FROM conflicts')
        self.count['retained_rows'] = self.scalar('SELECT count(*) FROM rows')
        self.count['analysis_rows'] = self.scalar('SELECT count(*) FROM clean')
        self.source = {'path':str(path),'size_bytes':path.stat().st_size,
                       'modified_ns':path.stat().st_mtime_ns,'limit':self.args.limit}

    def insert_batch(self,q,batch):
        # Normal path uses one batched transaction; unique ID collisions audited.
        for r in batch:
            try:
                self.db.execute(q,r)
            except sqlite3.IntegrityError:
                old = self.db.execute('SELECT raw_hash FROM rows WHERE record_key=?',(r[1],)).fetchone()[0]
                if old == r[2]:
                    self.count['identical_id_duplicates'] += 1
                else:
                    self.count['conflicting_duplicate_occurrences'] += 1
                    self.db.execute('INSERT OR IGNORE INTO conflicts VALUES (?)',(r[1],))
        self.db.commit()

    def scalar(self,q):
        return self.db.execute(q).fetchone()[0]

    def export(self,name,title,sql,note=''):
        print('  '+name,flush=True)
        started=time.monotonic()
        last_progress=[started]
        def heartbeat():
            now=time.monotonic()
            if now-last_progress[0]>=15:
                print(f'    {name}: SQL dang xu ly ({now-started:.0f}s)...',flush=True)
                last_progress[0]=now
            return 0
        self.db.set_progress_handler(heartbeat,100000)
        cursor = self.db.execute(sql)
        headers = [d[0] for d in cursor.description]
        preview=[]
        n=0
        with (self.csvdir/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f)
            w.writerow(headers)
            for r in cursor:
                # Stop Excel formula interpretation of untrusted source text.
                w.writerow([("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for v in r])
                if len(preview)<10:
                    preview.append(r)
                n+=1
        self.db.set_progress_handler(None,0)
        print(f'    xong: {n:,} dong, {time.monotonic()-started:.1f}s',flush=True)
        self.tables.append({'file':name+'.csv','title':title,'rows':n,'note':note,'columns':headers,'preview':preview})
        (self.out/'table_catalog.json').write_text(json.dumps(self.tables,ensure_ascii=False,indent=2),encoding='utf-8')
        return preview

    def quality(self):
        self.export('01_field_coverage','Độ phủ trường chuẩn hóa',
            ' UNION ALL '.join(f"SELECT '{k}' field,count(*) n,sum(CASE WHEN \"{k}\" IS NOT NULL AND CAST(\"{k}\" AS TEXT)<>'' THEN 1 ELSE 0 END) nonempty FROM clean" for k in TEXT_FIELDS+NUM_FIELDS+['decision_date','publish_date','peer_key']),
            'Đếm trên dòng sau loại ID trùng và loại toàn bộ ID có nội dung mâu thuẫn.')
        self.export('02_conflicting_ids','ID có nhiều nội dung: loại khỏi phân tích',
                    'SELECT r.record_key,r.line_no FROM rows r JOIN conflicts c USING(record_key)')
        self.export('03_numeric_quality','Giá, lượng, số nhà thầu và ngày bất thường', '''
        SELECT 'price_nonpositive' issue,count(*) n FROM clean WHERE price<=0
        UNION ALL SELECT 'quantity_nonpositive',count(*) FROM clean WHERE qty<=0
        UNION ALL SELECT 'bidders_fractional',count(*) FROM clean WHERE bidders IS NOT NULL AND abs(bidders-round(bidders))>0.00000001
        UNION ALL SELECT 'bidders_nonpositive',count(*) FROM clean WHERE bidders<=0
        UNION ALL SELECT 'publish_before_decision',count(*) FROM clean WHERE lag_days<0
        UNION ALL SELECT 'multiple_supplier_members',count(*) FROM clean WHERE supplier_members>1
        UNION ALL SELECT 'unknown_currency',count(*) FROM clean WHERE currency=''
        UNION ALL SELECT 'missing_tender',count(*) FROM clean WHERE tender=''
        UNION ALL SELECT 'missing_strict_product_key',count(*) FROM clean WHERE product_key IS NULL
        ''')
        self.export('04_bidders_raw','Phân bố nguyên trạng trường số nhà thầu',
                    'SELECT bidders,count(*) item_rows,count(DISTINCT NULLIF(tender,\'\')) notices FROM clean GROUP BY bidders ORDER BY item_rows DESC',
                    'Chưa coi trường này là số nhà thầu thực tế. Một thông báo có thể xuất hiện ở nhiều giá trị.')
        self.export('05_price_field_comparison','Đối chiếu donGiaDuThau với donGia', '''
        SELECT CASE WHEN bid_price IS NULL OR reference_price IS NULL THEN 'missing'
          WHEN abs(bid_price-reference_price)<=max(0.000001,abs(bid_price)*0.00000001) THEN 'equal'
          ELSE 'different' END comparison,count(*) item_rows FROM clean GROUP BY comparison
        ''','Không dùng chênh lệch hai đơn giá này để tính tiết kiệm so với giá gói.')
        self.export('06_possible_duplicate_business_rows','Dòng giống nội dung nghiệp vụ nhưng khác ID', '''
        SELECT tender,product,model,unit,buyer,supplier,decision,price,qty,count(*) n,
        min(line_no) example_line FROM clean
        GROUP BY tender,product,model,unit,buyer,supplier,decision,price,qty
        HAVING count(*)>1 ORDER BY n DESC LIMIT 5000
        ''','Chỉ gợi ý rà soát; không tự xóa vì có thể là các lô khác nhau. Kết quả tối đa 5.000 nhóm.')

    def overview(self):
        agg = '''count(*) item_rows,count(DISTINCT NULLIF(tender,'')) notices,
        count(DISTINCT NULLIF(buyer,'')) buyers,count(DISTINCT NULLIF(supplier,'')) supplier_groups,
        count(value_proxy) value_eligible_rows,sum(value_proxy) value_proxy'''
        for field,title in [('month','Thời gian theo tháng quyết định'),('category','Danh mục nguồn nếu có; không dùng chungLoai'),
                            ('province','Địa điểm theo nhãn nguồn'),('origin','Xuất xứ nguyên trạng'),
                            ('method','Hình thức lựa chọn nhà thầu'),('buyer','Bên mua'),('supplier','Nhà cung cấp / liên danh'),
                            ('currency','Tiền tệ ghi nhận')]:
            # Currency-specific sums, including separate unknown-currency bucket.
            self.export('10_'+field,title,f'SELECT {field},'+('' if field=='currency' else 'currency,')+f'{agg} FROM clean GROUP BY {field}'+('' if field=='currency' else ',currency')+' ORDER BY value_proxy DESC',
                        'value_proxy = giá đã chọn × khối lượng dương; fallback là kịch bản thăm dò, trong dữ liệu quan sát; không phải thanh toán. Tiền tệ rỗng cần xác minh. Không cộng số thông báo giữa các nhóm.')
        self.export('11_identity_dictionary','Tra mã bên mua và nhà cung cấp', '''
        SELECT 'buyer' kind,buyer entity,buyer_name label,count(*) item_rows FROM clean WHERE buyer<>'' GROUP BY buyer,buyer_name
        UNION ALL SELECT 'supplier',supplier,supplier_name,count(*) FROM clean WHERE supplier<>'' GROUP BY supplier,supplier_name
        ''','Liên danh được giữ nguyên một nhóm, không nhân giá trị cho từng thành viên. Mã được ưu tiên hơn tên.')
        self.export('12_origin_class','Xuất xứ Việt Nam và các nhãn còn lại', '''
        SELECT CASE WHEN origin IN ('việt nam','viet nam','vietnam','vn') THEN 'Vietnam_exact'
        WHEN origin='' THEN 'missing' ELSE 'other_or_mixed_unverified' END origin_class,
        currency,count(*) item_rows,sum(value_proxy) value_proxy FROM clean GROUP BY origin_class,currency
        ''','Không gộp mọi nhãn còn lại thành nhập khẩu: có nhãn nhiều nước và văn bản không chuẩn.')
        self.export('13_month_yoy','Biến động theo cùng tháng năm trước', '''
        WITH m AS (SELECT month,currency,count(*) n,count(DISTINCT NULLIF(tender,'')) notices,sum(value_proxy) v
          FROM clean WHERE month IS NOT NULL GROUP BY month,currency)
        SELECT a.month,a.currency,a.n item_rows,a.notices,a.v value_proxy,b.v previous_year_value,
        100.0*(a.v/b.v-1) yoy_pct FROM m a LEFT JOIN m b ON b.currency=a.currency
        AND b.month=printf('%04d',CAST(substr(a.month,1,4) AS INTEGER)-1)||substr(a.month,5)
        ORDER BY a.month,a.currency
        ''','Tháng biên có thể chưa đủ; thay đổi còn do phạm vi crawl/cơ cấu sản phẩm. Không gọi là tăng trưởng thị trường.')
        self.export('14_publish_lag','Độ trễ từ ngày quyết định đến ngày đăng', '''
        SELECT month,method,count(*) rows_with_dates,avg(lag_days) avg_days,min(lag_days) min_days,
        max(lag_days) max_days,sum(lag_days<0) negative_rows,sum(lag_days>30) over_30_days_rows
        FROM clean WHERE lag_days IS NOT NULL GROUP BY month,method
        ''','Đơn vị đếm là dòng hàng, không phải quyết định độc lập; không diễn giải thành vi phạm pháp lý.')

    def concentration(self):
        self.db.executescript('''
        CREATE TABLE buyer_supplier AS
        SELECT buyer,supplier,currency,count(*) item_rows,count(DISTINCT NULLIF(tender,'')) notices,
        sum(value_proxy) v FROM clean WHERE buyer<>'' AND supplier<>'' AND value_proxy>0
        GROUP BY buyer,supplier,currency;
        CREATE INDEX ix_bs ON buyer_supplier(buyer,currency);
        ''')
        self.export('20_buyer_supplier','Giá trị quan sát giữa bên mua và nhóm nhà cung cấp', '''
        SELECT *,v/sum(v) OVER(PARTITION BY buyer,currency) buyer_share,
        v/sum(v) OVER(PARTITION BY supplier,currency) supplier_share
        FROM buyer_supplier ORDER BY v DESC
        ''','Mẫu số chỉ gồm dòng có đủ bên mua, nhà cung cấp và giá trị; xem coverage để đánh giá thiếu hụt.')
        rows=self.export('21_buyer_concentration','Phụ thuộc nhà cung cấp theo bên mua', '''
        WITH x AS (SELECT *,v/sum(v) OVER(PARTITION BY buyer,currency) share,
          row_number() OVER(PARTITION BY buyer,currency ORDER BY v DESC,supplier) rn FROM buyer_supplier)
        SELECT buyer,currency,count(*) supplier_groups,sum(v) observed_value,
        max(share) top1_share,sum(CASE WHEN rn<=3 THEN share ELSE 0 END) top3_share,
        10000*sum(share*share) hhi,sum(item_rows) item_rows,
        max(CASE WHEN rn=1 THEN supplier END) top_supplier
        FROM x GROUP BY buyer,currency HAVING sum(item_rows)>=10 ORDER BY top1_share DESC,observed_value DESC
        ''','HHI mô tả cơ cấu quan sát, chưa phải kết luận độc quyền; phân biệt chuyên môn hóa mua sắm và phụ thuộc.')
        if rows:
            self.findings.append('Có bảng mức phụ thuộc nhà cung cấp theo bên mua (top1/top3/HHI). Ưu tiên bên mua có giá trị lớn và top1 cao, rồi kiểm tra nhóm sản phẩm và số thông báo trong bảng 20.')
        self.export('22_category_concentration','Tập trung theo danh mục, năm và tiền tệ', '''
        WITH s AS (SELECT category,year,currency,supplier,sum(value_proxy) v,count(*) n
          FROM clean WHERE category<>'' AND supplier<>'' AND value_proxy>0 AND year IS NOT NULL
          GROUP BY category,year,currency,supplier),
        x AS (SELECT *,v/sum(v) OVER(PARTITION BY category,year,currency) share FROM s)
        SELECT category,year,currency,count(*) supplier_groups,sum(n) item_rows,sum(v) observed_value,
        max(share) top1_share,10000*sum(share*share) hhi
        FROM x GROUP BY category,year,currency HAVING sum(n)>=10 ORDER BY observed_value DESC
        ''','Chỉ chạy với danh mục có trong nguồn; không tự phân loại tên thiết bị bằng từ khóa thiếu kiểm chứng.')
        self.export('23_repeat_relationships','Quan hệ bên mua–nhà cung cấp qua nhiều kỳ', '''
        SELECT buyer,supplier,currency,count(*) item_rows,count(DISTINCT NULLIF(tender,'')) notices,
        count(DISTINCT quarter) quarters,min(decision_date) first_date,max(decision_date) last_date,
        sum(value_proxy) value_proxy FROM clean WHERE buyer<>'' AND supplier<>''
        GROUP BY buyer,supplier,currency HAVING count(DISTINCT NULLIF(tender,''))>=3 ORDER BY value_proxy DESC
        ''','Nhà cung cấp lặp lại có thể do năng lực/chuyên môn; không phải bằng chứng thông thầu.')
        self.export('24_entity_value_coverage','Độ phủ giá trị và danh tính theo bên mua', '''
        SELECT buyer,currency,count(*) total_rows,count(value_proxy) priced_rows,
        sum(CASE WHEN supplier<>'' AND value_proxy>0 THEN value_proxy ELSE 0 END) concentration_numerator_base,
        sum(value_proxy) all_value_proxy FROM clean GROUP BY buyer,currency ORDER BY all_value_proxy DESC
        ''')

    def prices(self):
        print('Lap nhom so sanh gia nghiem ngat...',flush=True)
        self.db.executescript('''
        CREATE TABLE eligible_peers AS SELECT peer_key FROM clean
        WHERE peer_key IS NOT NULL AND price>0 AND tender<>'' AND buyer<>''
        GROUP BY peer_key HAVING count(DISTINCT tender)>=5 AND count(DISTINCT buyer)>=3;
        CREATE UNIQUE INDEX ix_ep ON eligible_peers(peer_key);
        -- Each notice is ONE price observation. Exclude notices with several prices
        -- for exactly the same strict item in the same quarter.
        CREATE TABLE peer_notices AS SELECT r.peer_key,r.tender,min(price) price,min(buyer) buyer,
        sum(value_proxy) v,sum(CASE WHEN qty>0 THEN qty END) qty,count(*) item_rows,
        min(line_no) example_line
        FROM clean r JOIN eligible_peers e USING(peer_key)
        WHERE price>0 AND tender<>'' AND buyer<>''
        GROUP BY r.peer_key,r.tender HAVING min(price)=max(price) AND count(DISTINCT buyer)=1;
        CREATE INDEX ix_pn ON peer_notices(peer_key);
        CREATE TABLE peer_stats AS
        WITH ranked AS (SELECT *,row_number() OVER(PARTITION BY peer_key ORDER BY price,tender) rn,
            count(*) OVER(PARTITION BY peer_key) n FROM peer_notices)
        SELECT peer_key,count(*) notices,count(DISTINCT buyer) buyers,
        min(price) min_price,max(price) max_price,avg(price) mean_notice_price,
        avg(CASE WHEN rn IN ((n+1)/2,(n+2)/2) THEN price END) median_price,
        min(CASE WHEN rn>=CAST((n-1)*0.1 AS INTEGER)+1 THEN price END) p10,
        min(CASE WHEN rn>=CAST((n-1)*0.25 AS INTEGER)+1 THEN price END) p25,
        min(CASE WHEN rn>=CAST((n-1)*0.75 AS INTEGER)+1 THEN price END) p75,
        min(CASE WHEN rn>=CAST((n-1)*0.9 AS INTEGER)+1 THEN price END) p90,
        min(example_line) example_line
        FROM ranked GROUP BY peer_key HAVING count(*)>=5 AND count(DISTINCT buyer)>=3;
        CREATE UNIQUE INDEX ix_ps ON peer_stats(peer_key);
        ''')
        self.export('30_price_dispersion','Phân tán giá trong nhóm hàng tương đồng cùng quý', '''
        SELECT s.*,s.p90/NULLIF(s.p10,0) p90_p10_ratio,r.product,r.model,r.maker,r.unit,r.origin,r.currency,r.quarter,r.spec
        FROM peer_stats s JOIN clean r ON r.line_no=s.example_line
        ORDER BY p90_p10_ratio DESC,notices DESC
        ''','Mỗi thông báo chỉ góp một mức giá. Trung vị thông báo, không phải trung vị dòng. Phân vị dùng floor((n-1)*p)+1. Nhóm ít quan sát cần thận trọng.')
        self.export('31_price_outliers','Giá cao hơn nhóm so sánh: danh sách rà soát', '''
        SELECT n.*,s.median_price,s.p25,s.p75,n.price/s.median_price ratio_to_median,
        r.product,r.model,r.unit,r.maker,r.currency,r.quarter
        FROM peer_notices n JOIN peer_stats s USING(peer_key) JOIN clean r ON r.line_no=n.example_line
        WHERE n.price>s.p75+1.5*(s.p75-s.p25) AND n.price>s.median_price*1.2
        ORDER BY ratio_to_median DESC
        ''','Cờ kiểm tra, không phải phát hiện sai phạm. Ngưỡng IQR và >20% chỉ là tham số sàng lọc.')
        self.export('32_benchmark_scenarios','Kịch bản giá tham chiếu ngoài bên mua đang xét', '''
        WITH bx AS (SELECT peer_key,buyer,sum(price) price_sum,count(*) n FROM peer_notices GROUP BY peer_key,buyer),
        allx AS (SELECT peer_key,sum(price) price_sum,count(*) n FROM peer_notices GROUP BY peer_key),
        bench AS (SELECT n.*, (a.price_sum-b.price_sum)/(a.n-b.n) other_buyers_mean,
          a.n-b.n other_notices FROM peer_notices n JOIN bx b USING(peer_key,buyer)
          JOIN allx a USING(peer_key) JOIN peer_stats s USING(peer_key)
          WHERE a.n-b.n>=3)
        SELECT *,max(price-other_buyers_mean,0)*qty gross_scenario_gap
        FROM bench WHERE qty>0 ORDER BY gross_scenario_gap DESC
        ''','Kịch bản mô tả dùng giá bình quân thông báo của CÁC BÊN MUA KHÁC, không phải tiết kiệm khả thi. Chưa kiểm soát thuế, tiền tệ thiếu, điều kiện giao hàng và quy mô. Không cộng toàn bảng thành cam kết tiết kiệm.')
        self.export('33_price_volume','Giá và quy mô đặt mua trong cùng nhóm', '''
        SELECT n.*,s.median_price,n.price/s.median_price relative_price
        FROM peer_notices n JOIN peer_stats s USING(peer_key) WHERE n.qty>0 ORDER BY n.peer_key,n.qty
        ''','Dùng để kiểm tra giả thuyết chiết khấu theo lượng; không hồi quy gộp các sản phẩm khác nhau.')
        self.export('34_strict_product_time','Biến động giá cùng sản phẩm giữa các quý', '''
        WITH x AS (SELECT r.product_key,r.quarter,r.product,r.model,r.unit,r.currency,s.notices,s.buyers,s.median_price
          FROM peer_stats s JOIN clean r ON r.line_no=s.example_line),
        y AS (SELECT *,lag(quarter) OVER(PARTITION BY product_key ORDER BY quarter) previous_quarter,
          lag(median_price) OVER(PARTITION BY product_key ORDER BY quarter) previous_median FROM x)
        SELECT *,100*(median_price/previous_median-1) change_pct FROM y ORDER BY product_key,quarter
        ''','Kỳ trước là quý quan sát gần nhất, có thể không liền kề. Không coi là chỉ số lạm phát giá thị trường.')
        self.export('35_normalization_candidates','Cùng mã/hãng/đơn vị nhưng khác tên hoặc cấu hình', """
        SELECT model,maker,unit,origin,currency,count(*) item_rows,
        count(DISTINCT product) product_name_variants,count(DISTINCT spec) spec_variants,
        count(DISTINCT NULLIF(tender,'')) notices,sum(value_proxy) value_proxy,min(line_no) example_line
        FROM clean WHERE model<>'' AND maker<>'' AND unit<>''
        GROUP BY model,maker,unit,origin,currency
        HAVING count(DISTINCT product)>1 OR count(DISTINCT spec)>1 ORDER BY value_proxy DESC
        """,'Ứng viên chuẩn hóa để mở rộng độ phủ so sánh. Cùng mã chưa bảo đảm cùng quy cách; không tự gộp giá.')
        self.export('36_price_volume_correlation','Tương quan log(giá) và log(lượng) trong nhóm', """
        WITH a AS (SELECT n.peer_key,ln_positive(n.price) x,ln_positive(n.qty) y
          FROM peer_notices n JOIN peer_stats s USING(peer_key) WHERE n.qty>0 AND n.price>0),
        b AS (SELECT peer_key,count(*) n,avg(x) mx,avg(y) my FROM a GROUP BY peer_key HAVING count(*)>=10),
        c AS (SELECT a.peer_key,b.n,sum((x-mx)*(y-my)) cov,
          sum((x-mx)*(x-mx)) vx,sum((y-my)*(y-my)) vy FROM a JOIN b USING(peer_key) GROUP BY a.peer_key)
        SELECT *,cov/NULLIF(sqrt_positive(vx*vy),0) pearson_log_price_quantity FROM c
        WHERE vx>0 AND vy>0 ORDER BY pearson_log_price_quantity
        """,'Ít nhất 10 thông báo trong cùng sản phẩm–quý. Tương quan âm gợi ý kiểm tra chiết khấu theo lượng, không chứng minh tác động nhân quả; không có hiệu chỉnh đa kiểm định.')
        n=self.scalar('SELECT count(*) FROM peer_stats')
        eligible=self.scalar('SELECT count(*) FROM clean WHERE peer_key IS NOT NULL AND price>0')
        self.findings.append(f'Có {n:,} nhóm hàng–quý đạt ít nhất 5 thông báo và 3 bên mua sau kiểm tra nhất quán; {eligible:,} dòng có khóa so sánh nghiêm ngặt và giá dương. Nếu ít nhóm, cần chuẩn hóa mã/quy cách rồi chạy lại; không nới lỏng để ép ra insight.')
        self.status.append(('So sánh giá', 'DONE' if n else 'NO_COMPARABLE_GROUPS',str(n)+' nhóm đạt điều kiện'))

    def package_modules(self):
        # One maTbmt, no mixing of multiple award decisions or inconsistent measures.
        self.db.executescript('''
        CREATE TABLE packages AS SELECT tender,count(*) item_rows,
        count(DISTINCT decision) decision_variants,count(DISTINCT buyer) buyer_variants,
        count(DISTINCT currency) currency_variants,min(currency) currency,
        count(bidders) bidders_nonnull,min(bidders) bidders_min,max(bidders) bidders_max,
        count(budget) budget_nonnull,min(budget) budget_min,max(budget) budget_max,
        count(award) award_nonnull,min(award) award_min,max(award) award_max,
        min(buyer) buyer,min(method) method,min(month) month
        FROM clean WHERE tender<>'' GROUP BY tender;
        ''')
        self.export('40_package_measure_audit','Kiểm tra cấp thông báo: không cộng giá gói lặp theo dòng',
                    'SELECT * FROM packages ORDER BY item_rows DESC',
                    'Một maTbmt không bảo đảm là một hợp đồng/lô. Nhiều quyết định hoặc nhiều bên mua bị loại khỏi mô-đun chỉ tiêu cấp gói.')
        countvalid = '''decision_variants<=1 AND buyer_variants=1 AND buyer<>'' AND currency_variants=1
          AND bidders_nonnull=item_rows AND bidders_min=bidders_max AND bidders_min>=1
          AND abs(bidders_min-round(bidders_min))<0.00000001'''
        savingsvalid = '''decision_variants<=1 AND buyer_variants=1 AND buyer<>'' AND currency_variants=1
          AND budget_nonnull=item_rows AND award_nonnull=item_rows
          AND budget_min=budget_max AND award_min=award_max AND budget_min>0 AND award_min>=0'''
        if self.args.confirm_bidders_package_count:
            self.export('41_competition','Cạnh tranh: mỗi thông báo đủ điều kiện đếm một lần',f'''
            SELECT method,CASE WHEN bidders_min=1 THEN '1' WHEN bidders_min=2 THEN '2' ELSE '3+' END bidders_group,
            count(*) notices FROM packages WHERE {countvalid} GROUP BY method,bidders_group
            ''','Chỉ có ý nghĩa sau khi người chạy xác nhận field là số nhà thầu tại cấp thông báo; thiếu/lẻ/mâu thuẫn bị loại.')
            self.status.append(('Cạnh tranh','ENABLED_BY_USER',str(self.scalar('SELECT count(*) FROM packages WHERE '+countvalid))+' thông báo đạt kiểm tra'))
        else:
            self.status.append(('Cạnh tranh','NEEDS_SEMANTIC_CONFIRMATION','Xem 04 và 40; chưa gọi 1.5555 là số nhà thầu.'))
        if self.args.confirm_package_values and self.aliases['budget'] and self.aliases['award']:
            self.export('42_savings','Chênh lệch giá gói và giá trúng thầu',f'''
            SELECT tender,buyer,method,month,currency,budget_min budget,award_min award,
            100.0*(budget_min-award_min)/budget_min savings_pct,
            CASE WHEN {countvalid} THEN bidders_min END bidders FROM packages WHERE {savingsvalid}
            ORDER BY savings_pct
            ''','Không cộng theo dòng hàng. Tỷ lệ âm được giữ để rà soát; đây không phải tiết kiệm ngân sách đã thực hiện.')
            self.export('43_low_savings','Gói có chênh lệch dưới 1%',f'''
            SELECT method,currency,count(*) eligible_notices,
            sum(award_min>budget_min) award_above_budget,
            sum((budget_min-award_min)/budget_min>=0 AND (budget_min-award_min)/budget_min<0.01) savings_under_1pct,
            100.0*sum(budget_min-award_min)/sum(budget_min) weighted_savings_pct
            FROM packages WHERE {savingsvalid} GROUP BY method,currency
            ''')
            if self.args.confirm_bidders_package_count:
                self.export('44_competition_savings','Cạnh tranh và chênh lệch giá gói',f'''
                SELECT method,currency,CASE WHEN bidders_min<=2 THEN CAST(bidders_min AS TEXT) ELSE '3+' END bidders_group,
                count(*) notices,avg(100.0*(budget_min-award_min)/budget_min) mean_savings_pct
                FROM packages WHERE {savingsvalid} AND {countvalid} GROUP BY method,currency,bidders_group
                ''','Mối liên hệ mô tả, chưa kiểm soát loại hàng/quy mô/năm nên không kết luận nhân quả.')
            self.status.append(('Tiết kiệm cấp gói','ENABLED_BY_USER',str(self.scalar('SELECT count(*) FROM packages WHERE '+savingsvalid))+' thông báo đạt kiểm tra'))
        else:
            self.status.append(('Tiết kiệm cấp gói','MISSING_VERIFIED_FIELDS','Cần mapping budget/award cùng cấp gói và --confirm-package-values.'))

# ---------- V2: provenance, conservative normalization, optional sources ----------
import functools
import io


@functools.lru_cache(maxsize=50000)
def clean_label(s):
    return re.sub(r'\s+', ' ', norm(s).replace('®','').replace('™','')).strip()


COUNTRY_ALIASES = {
 'VN':['việt nam','viet nam','vietnam','vn'], 'US':['mỹ','hoa kỳ','usa','united states','u.s.a.'],
 'DE':['đức','germany'], 'JP':['nhật bản','nhật','japan'], 'CN':['trung quốc','china'],
 'KR':['hàn quốc','korea','south korea'], 'FR':['pháp','france'], 'GB':['anh','uk','united kingdom'],
 'IT':['ý','italy'], 'CH':['thụy sĩ','switzerland'], 'SE':['thụy điển','sweden'],
 'FI':['phần lan','finland'], 'DK':['đan mạch','denmark'], 'NL':['hà lan','netherlands'],
 'BE':['bỉ','belgium'], 'AT':['áo','austria'], 'ES':['tây ban nha','spain'],
 'IE':['ireland','ai-len','ai len'], 'IN':['ấn độ','india'], 'TH':['thái lan','thailand'],
 'MY':['malaysia','ma-lai-xi-a'], 'SG':['singapore'], 'ID':['indonesia'], 'TW':['đài loan','taiwan'],
 'AU':['úc','australia'], 'CA':['canada'], 'IL':['israel'], 'PL':['ba lan','poland'],
 'CZ':['cộng hòa séc','czech republic'], 'HU':['hungary'], 'RU':['nga','russia']
}
COUNTRY_LOOKUP = {a:c for c,aa in COUNTRY_ALIASES.items() for a in aa}


@functools.lru_cache(maxsize=100000)
def country_value(raw):
    raw = clean_label(raw)
    if not raw:
        return '', 'missing'
    if raw in COUNTRY_LOOKUP:
        return COUNTRY_LOOKUP[raw], 'exact_alias'
    tokens = [t.strip() for t in re.split(r'[/;|\n]+',raw)]
    codes=sorted(set(COUNTRY_LOOKUP[t] for t in tokens if t in COUNTRY_LOOKUP))
    # A maker/country composite is a parsed candidate, not verified origin.
    if len(codes)==1:
        return codes[0], 'composite_candidate'
    if len(codes)>1:
        return '|'.join(codes),'multiple_countries'
    return '', 'unresolved'


def valid_label(s):
    return bool(s and s not in {'-','--','_','___','.','n/a','na','0','không rõ','khong ro','khác','khac','none','null'})


def read_records(path):
    """Auxiliary JSON/JSONL input; raise with line number instead of silent drops."""
    path=Path(path)
    def records(obj):
        if isinstance(obj,list):
            for x in obj:
                yield from records(x)
        elif isinstance(obj,dict):
            if isinstance(obj.get('page'),dict) and 'content' in obj['page']:
                yield from records(obj['page']['content'])
            elif isinstance(obj.get('content'),list):
                yield from records(obj['content'])
            elif '_source' in obj:
                yield from records(obj['_source'])
            else:
                yield obj
        else:
            raise ValueError('Nguon phu can JSON object/array')
    opener=gzip.open if path.suffix.lower()=='.gz' else open
    with opener(path,'rt',encoding='utf-8-sig') as f:
        if path.name.lower().endswith(('.json','.json.gz')):
            yield from records(json.load(f))
        else:
            for ln,line in enumerate(f,1):
                if not line.strip():continue
                try:
                    yield from records(json.loads(line))
                except (ValueError,TypeError) as e:
                    raise ValueError(f'{path.name}, dong {ln}: {e}') from e


def version_number(x):
    s=norm(x)
    return int(s) if re.fullmatch(r'\d{1,9}',s) else -1


def epochval(x):
    try:
        v=dt.datetime.fromisoformat(str(x).replace('Z','+00:00'))
        if v.tzinfo is None:v=v.replace(tzinfo=dt.timezone(dt.timedelta(hours=7)))
        return v.timestamp()
    except (ValueError,TypeError,OverflowError):return -1


class AnalyzerV2(Analyzer):
    def save_ingest_checkpoint(self):
        state={'source':self.source,'counts':dict(self.count),'profile':self.profile,
               'mapping':[[a,b,n] for (a,b),n in self.mapping.items()],
               'parse_failures':dict(self.parsefail),'aliases':self.aliases,'arguments':vars(self.args)}
        (self.out/'ingest_checkpoint.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')

    def resume_37b(self):
        required={'rows','conflicts','explore_stats','explore_notices','peer_stats','peer_notices','buyer_supplier','dependence','packages'}
        present={x[0] for x in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not required.issubset(present):
            raise ValueError('SQLite chua den buoc 37b hoac khong phai v2. Thieu: '+', '.join(sorted(required-present)))
        columns={x[1] for x in self.db.execute('PRAGMA table_info(rows)')}
        if not {'line_no','candidate_key','price_source','bid_price'}.issubset(columns):
            raise ValueError('--resume can database v2, khong phai v1.')
        print('Dung lai database cu; KHONG doc lai JSONL.',flush=True)
        started=time.monotonic();tick=[started]
        def heartbeat():
            now=time.monotonic()
            if now-tick[0]>=15:
                print(f'  Dang tao index ({now-started:.0f}s)...',flush=True);tick[0]=now
            return 0
        self.db.set_progress_handler(heartbeat,100000)
        self.db.execute('CREATE UNIQUE INDEX IF NOT EXISTS ix_rows_line_no ON rows(line_no)')
        self.db.execute('CREATE INDEX IF NOT EXISTS ix_rows_candidate_quarter ON rows(candidate_key,quarter)')
        self.db.commit();self.db.set_progress_handler(None,0)
        print(f'Index san sang ({time.monotonic()-started:.1f}s).',flush=True)
        checkpoint=self.out/'ingest_checkpoint.json'
        previous_manifest=self.out/'run_manifest.json'
        self.resume_metadata_incomplete=False
        if checkpoint.is_file():
            state=json.loads(checkpoint.read_text(encoding='utf-8'))
            self.source=state['source'];self.count=collections.Counter(state['counts'])
            self.profile=state['profile'];self.aliases=state['aliases']
            self.mapping=collections.Counter({(a,b):n for a,b,n in state['mapping']})
            self.parsefail=collections.Counter(state['parse_failures'])
            previous_args=state.get('arguments',{})
        elif previous_manifest.is_file():
            state=json.loads(previous_manifest.read_text(encoding='utf-8'))
            self.source=state['source'];self.count=collections.Counter(state['counts'])
            self.aliases=state.get('config',self.aliases)
            self.mapping=collections.Counter({(r['canonical'],r['source']):r['matched_rows'] for r in state.get('resolved_mapping',[])})
            self.parsefail=collections.Counter(state.get('parse_failures',{}))
            profile_file=self.out/'schema_profile.json'
            if profile_file.is_file():
                self.profile={r['field']:{k:v for k,v in r.items() if k!='field'} for r in json.loads(profile_file.read_text(encoding='utf-8'))}
            previous_args=state.get('arguments',{})
            self.resume_metadata_incomplete=bool(self.source.get('metadata_incomplete'))
        else:
            previous_args={};self.resume_metadata_incomplete=True
            self.source={'path':self.args.input,'resumed_from':str(self.out/'analysis.sqlite'),
                         'limit':None,'metadata_incomplete':True}
            self.count=collections.Counter({'analysis_rows':self.scalar('SELECT count(*) FROM clean'),
              'retained_rows':self.scalar('SELECT count(*) FROM rows'),
              'conflicting_ids':self.scalar('SELECT count(*) FROM conflicts')})
            print('Luu y: v2 cu chua luu checkpoint metadata; bao cao danh dau phan metadata dau vao khong khoi phuc duoc.',flush=True)
        for key in ['price_mode','confirm_price_equivalence','number_format','limit','confirm_bidders_package_count','confirm_package_values']:
            if key in previous_args:setattr(self.args,key,previous_args[key])
        # Recover completed output catalog; do not include interrupted 37b or later outputs.
        import ast
        descriptions={}
        tree=ast.parse(Path(__file__).read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='export' and len(node.args)>=3:
                if all(isinstance(node.args[i],ast.Constant) and isinstance(node.args[i].value,str) for i in [0,1]):
                    descriptions[node.args[0].value+'.csv']=(node.args[1].value,
                      node.args[3].value if len(node.args)>3 and isinstance(node.args[3],ast.Constant) else '')
        catalog=self.out/'table_catalog.json'
        cached={r['file']:r for r in json.loads(catalog.read_text(encoding='utf-8'))} if catalog.is_file() else {}
        def was_completed(name):
            return not name.startswith(('37b_','38_','39_','39b_','39c_','50_','51_','60_','61_','62_','63_','64_','65_','66_','67_'))
        for file in sorted(self.csvdir.glob('*.csv')):
            if not was_completed(file.name):continue
            if file.name in cached:
                self.tables.append(cached[file.name]);continue
            with file.open(encoding='utf-8-sig',newline='') as f:
                reader=csv.reader(f);headers=next(reader,None)
                if not headers:continue
                preview=[];n=0
                for row in reader:
                    if len(preview)<10:preview.append(row)
                    n+=1
            title,note=descriptions.get(file.name,(file.stem,'Bảng đã hoàn tất trước khi chạy tiếp.'))
            self.tables.append({'file':file.name,'title':title,'rows':n,'note':note,'columns':headers,'preview':preview})
        self.status=[('So sánh giá A','DONE',str(self.scalar('SELECT count(*) FROM peer_stats'))+' nhóm, tái sử dụng kết quả đã tính.'),
          ('Chạy tiếp','RESUMED_AT_37b','Giữ dữ liệu và các bảng tổng hợp; bổ sung index cho JOIN.'),
          ('Cạnh tranh / tiết kiệm','SEE_EXISTING_TABLES','Các bảng 41–44 nếu có được giữ nguyên từ lần chạy trước.')]
        self.finish_exploratory()
        # Only rebuild optional derived tables. Source equipment and prior aggregations stay intact.
        for name in ['notice_parties','org_raw','org_unique','contract_raw','contract_ranked','contract_latest',
                     'contract_selected','contract_link','contract_performance']:
            self.db.execute('DROP TABLE IF EXISTS "'+name+'"')
        self.db.commit()
        self.external_sources()
        self.reports()

    def enrich(self,d,raw):
        bid,ref=d['price'],d['reference_price']
        d['bid_price']=bid
        d['raw_type']=norm(raw['raw_type'])
        conflict=(bid is not None and ref is not None and
                  abs(bid-ref)>max(0.000001,abs(bid)*0.00000001))
        if conflict:
            selected,source=None,'conflict_excluded'
        elif bid is not None:
            selected,source=bid,('both_equal' if ref is not None else 'bid_only')
        elif ref is not None and self.args.price_mode=='fallback':
            selected,source=ref,'donGia_fallback'
        else:
            selected,source=None,'missing_or_mode_excluded'
        d['price'],d['price_source']=selected,source
        d['price_family']=('confirmed_equivalent' if self.args.confirm_price_equivalence else
                           ('donGia' if source=='donGia_fallback' else 'bid'))
        q=d['qty']
        d['value_proxy']=(q*selected if q is not None and selected is not None and q>0 and selected>0 and math.isfinite(q*selected) else None)
        # Do not interpret free-text chungLoai as a product taxonomy.
        if not valid_label(d['category']):d['category']=''
        d['country'],d['country_status']=country_value(d['origin'])
        d['model_clean']=clean_label(d['model'])
        d['maker_clean']=clean_label(d['maker'])
        unit=clean_label(d['unit'])
        d['unit_clean']={'cai':'cái','chiec':'chiếc','hop':'hộp','lo':'lọ','bo':'bộ'}.get(unit,unit)
        model=d['model_clean']
        d['model_flag']=('missing' if not valid_label(model) else
          'wildcard_or_range' if re.search(r'x{2,}|\*|~|\.\.\.',model) else 'literal_candidate')
        if d['product_key']:
            d['product_key']=digest(d['product_key']+'|'+d['price_family'])
            d['peer_key']=(d['product_key']+'|'+d['quarter']) if d['quarter'] else None
        # Recognized exact country aliases may merge; composites keep full original.
        origin_key=d['country'] if d['country_status']=='exact_alias' else d['origin']
        base=[model,d['maker_clean'],d['unit_clean'],origin_key,d['currency'],d['price_family']]
        ready=(d['model_flag']=='literal_candidate' and all(valid_label(s) for s in base[:4]))
        d['review_key']=digest(json.dumps(base+[clean_label(d['spec'])],ensure_ascii=False)) if ready and valid_label(d['spec']) else None
        d['candidate_key']=digest(json.dumps(base,ensure_ascii=False)) if ready else None

    def extended_analysis(self):
        self.export('07_price_sources','Giá chọn, nguồn giá và mâu thuẫn theo năm', '''
        SELECT year,price_source,count(*) item_rows,count(price) numeric_price_rows,
        count(value_proxy) value_rows,sum(value_proxy) value_proxy FROM clean GROUP BY year,price_source ORDER BY year,price_source
        ''','Fallback là kịch bản thăm dò. Hai giá mâu thuẫn loại khỏi tính giá trị; vẫn giữ dòng và giá gốc trong SQLite.')
        self.export('08_year_coverage','Độ phủ giá theo năm: trước và sau bổ sung', '''
        SELECT year,count(*) total_rows,count(bid_price) bid_price_rows,count(reference_price) donGia_rows,
        count(price) selected_price_rows,count(value_proxy) value_rows,
        100.0*count(value_proxy)/count(*) value_coverage_pct,
        sum(price_source='conflict_excluded') conflicts FROM clean GROUP BY year ORDER BY year
        ''')
        self.export('09_price_conflicts','Hai giá không bằng nhau: cần xác minh', '''
        SELECT line_no,record_key,tender,product,bid_price,reference_price,price_source
        FROM clean WHERE price_source='conflict_excluded' ORDER BY line_no
        ''')
        self.export('15_month_source_coverage','Theo tháng và nguồn giá: phát hiện đứt gãy dữ liệu', '''
        SELECT month,currency,price_source,count(*) item_rows,count(value_proxy) value_rows,sum(value_proxy) value_proxy
        FROM clean GROUP BY month,currency,price_source ORDER BY month,currency,price_source
        ''','Đọc cùng bảng 13. Không coi thay đổi coverage/cơ cấu nguồn là tăng trưởng thị trường.')
        self.export('16_country_cleaning','Chuẩn hóa xuất xứ bảo thủ và độ tin cậy', '''
        SELECT country,country_status,currency,count(*) item_rows,count(value_proxy) value_rows,sum(value_proxy) value_proxy
        FROM clean GROUP BY country,country_status,currency ORDER BY value_proxy DESC
        ''','Chỉ exact_alias khớp nguyên nhãn quốc gia. composite_candidate chưa được xác minh. unresolved không đồng nghĩa nước ngoài.')
        self.export('17_origin_dictionary','Từ điển nhãn xuất xứ cần rà soát', '''
        SELECT origin,country,country_status,count(*) item_rows FROM clean
        GROUP BY origin,country,country_status ORDER BY item_rows DESC
        ''')
        self.export('18_raw_type_audit','chungLoai nguyên trạng: không phải danh mục chuẩn', '''
        SELECT raw_type,count(*) item_rows,count(DISTINCT model) model_variants FROM clean GROUP BY raw_type ORDER BY item_rows DESC
        ''')
        # One explicit sensitivity table: do rankings change with the price source?
        self.export('25_supplier_price_sensitivity','Độ nhạy thứ hạng nhà cung cấp khi bổ sung donGia', '''
        WITH v AS (SELECT supplier,currency,
        sum(CASE WHEN price_source IN ('bid_only','both_equal') THEN value_proxy ELSE 0 END) bid_value,
        sum(CASE WHEN price_source='donGia_fallback' THEN value_proxy ELSE 0 END) fallback_value,
        sum(value_proxy) combined_value,count(*) all_rows,count(value_proxy) priced_rows
        FROM clean WHERE supplier<>'' GROUP BY supplier,currency),
        r AS (SELECT *,CASE WHEN bid_value>0 THEN rank() OVER(PARTITION BY currency ORDER BY bid_value DESC) END bid_rank,
          CASE WHEN combined_value>0 THEN rank() OVER(PARTITION BY currency ORDER BY combined_value DESC) END combined_rank FROM v)
        SELECT *,bid_rank-combined_rank rank_change FROM r ORDER BY combined_value DESC
        ''','So sánh hai kịch bản trên cùng tập dữ liệu; combined không khẳng định hai trường đồng nghĩa. Nhà cung cấp không có giá bid không có bid_rank.')
        self.db.executescript('''
        CREATE TABLE dependence AS
        WITH v AS (SELECT buyer,supplier,year,currency,count(*) n,sum(value_proxy) v
          FROM clean WHERE buyer<>'' AND supplier<>'' AND value_proxy>0 AND year IS NOT NULL
          GROUP BY buyer,supplier,year,currency),
        x AS (SELECT *,v/sum(v) OVER(PARTITION BY buyer,year,currency) share,
          row_number() OVER(PARTITION BY buyer,year,currency ORDER BY v DESC,supplier) rn FROM v),
        b AS (SELECT buyer,year,currency,count(*) all_rows,count(value_proxy) priced_rows,
          count(DISTINCT NULLIF(tender,'')) notices FROM clean GROUP BY buyer,year,currency)
        SELECT x.buyer,x.year,x.currency,count(*) supplier_groups,max(share) top1_share,
          sum(CASE WHEN rn<=3 THEN share ELSE 0 END) top3_share,10000*sum(share*share) hhi,
          max(CASE WHEN rn=1 THEN supplier END) top_supplier,sum(v) observed_value,
          b.all_rows,b.priced_rows,b.notices,1.0*b.priced_rows/b.all_rows price_coverage
        FROM x JOIN b USING(buyer,year,currency) GROUP BY x.buyer,x.year,x.currency;
        ''')
        self.export('26_dependence_year','Phụ thuộc theo năm, kèm số thông báo và độ phủ', '''
        SELECT *,CASE WHEN notices>=5 AND price_coverage>=0.8 THEN 'eligible_for_review' ELSE 'thin_or_incomplete' END evidence
        FROM dependence ORDER BY observed_value DESC
        ''','Năm quyết định, không phải năm thanh toán. Tỷ trọng trong phần có đủ danh tính và giá trị. >=5 thông báo và coverage >=80% chỉ là ngưỡng sàng lọc.')
        self.export('27_source_specific_concentration','Mức tập trung tách riêng nguồn giá', '''
        WITH v AS (SELECT buyer,year,currency,price_family,supplier,sum(value_proxy) v
          FROM clean WHERE buyer<>'' AND supplier<>'' AND value_proxy>0 GROUP BY buyer,year,currency,price_family,supplier),
        x AS (SELECT *,v/sum(v) OVER(PARTITION BY buyer,year,currency,price_family) share FROM v)
        SELECT buyer,year,currency,price_family,count(*) supplier_groups,sum(v) value_proxy,
          max(share) top1_share,10000*sum(share*share) hhi FROM x GROUP BY buyer,year,currency,price_family
        ORDER BY value_proxy DESC
        ''')
        self.exploratory_peers()

    def exploratory_peers(self):
        print('Phan tich nhom B (cung cau hinh) va C (ung vien)...',flush=True)
        self.db.executescript('''
        CREATE TABLE explore_notices AS
        WITH i AS (
          SELECT 'B_same_spec' tier,review_key k,* FROM clean WHERE review_key IS NOT NULL
          UNION ALL SELECT 'C_review_only',candidate_key,* FROM clean WHERE candidate_key IS NOT NULL),
        n AS (SELECT tier,k,quarter,tender,min(price) price,max(price) max_price,
          min(buyer) buyer,count(DISTINCT buyer) buyer_variants,sum(CASE WHEN qty>0 THEN qty END) qty,
          count(*) item_rows,count(DISTINCT spec) specs,count(DISTINCT product) names,min(line_no) example_line
          FROM i WHERE price>0 AND quarter IS NOT NULL AND tender<>'' AND buyer<>''
          GROUP BY tier,k,quarter,tender)
        SELECT * FROM n;
        CREATE INDEX ix_explore ON explore_notices(tier,k,quarter);
        CREATE TABLE explore_stats AS
        WITH r AS (SELECT *,row_number() OVER(PARTITION BY tier,k,quarter ORDER BY price,tender) rn,
          count(*) OVER(PARTITION BY tier,k,quarter) n FROM explore_notices
          WHERE price=max_price AND buyer_variants=1),
        s AS (SELECT tier,k,quarter,count(*) notices,count(DISTINCT buyer) buyers,
          avg(CASE WHEN rn IN ((n+1)/2,(n+2)/2) THEN price END) median_price,
          min(price) min_price,max(price) max_price,
          min(CASE WHEN rn>=CAST((n-1)*0.1 AS INTEGER)+1 THEN price END) p10,
          min(CASE WHEN rn>=CAST((n-1)*0.9 AS INTEGER)+1 THEN price END) p90,
          min(example_line) example_line FROM r GROUP BY tier,k,quarter
          HAVING count(*)>=5 AND count(DISTINCT buyer)>=3)
        SELECT * FROM s;
        CREATE INDEX ix_es ON explore_stats(tier,k,quarter);
        ''')
        self.export('37_peer_tiers','So sánh theo tầng bằng chứng', '''
        SELECT s.*,s.p90/s.p10 p90_p10_ratio,s.max_price/s.min_price max_min_ratio,
        r.model,r.maker,r.unit,r.origin,r.currency,r.price_family,r.product,r.spec
        FROM explore_stats s JOIN clean r ON r.line_no=s.example_line ORDER BY tier,p90_p10_ratio DESC,notices DESC
        ''','B: khác tên nhưng cùng cấu hình chuẩn hóa nhẹ. C: chưa bảo đảm tương đương cấu hình/đóng gói, tuyệt đối không gọi khoảng giá là mua đắt hay tiền tiết kiệm. Mỗi thông báo một giá, cùng quý và cùng price_family.')
        self.finish_exploratory()

    def finish_exploratory(self):
        self.export('37b_candidate_groups','Nhóm C cần duyệt quy cách: danh sách riêng', """
        SELECT s.*,s.p90/s.p10 p90_p10_ratio,r.model,r.maker,r.unit,r.origin,r.currency,r.price_family
        FROM explore_stats s JOIN clean r ON r.line_no=s.example_line WHERE tier='C_review_only'
        ORDER BY p90_p10_ratio DESC,notices DESC
        """,'Chỉ là ứng viên. Xem các biến thể cấu hình trong 39b; không suy ra tiết kiệm từ khoảng giá nhóm C.')
        self.export('38_peer_exclusions','Độ phủ và loại trừ trong từng tầng', '''
        SELECT tier,count(*) notice_group_candidates,sum(price<>max_price) multiple_prices,
          sum(buyer_variants<>1) multiple_buyers,
          sum(price=max_price AND buyer_variants=1) consistent_observations
        FROM explore_notices GROUP BY tier
        ''','Cả A/B/C vẫn có thể bỏ sót nhóm quan trọng. Không có outlier không chứng minh thị trường đồng nhất giá.')
        self.export('39_review_rows','Chi tiết quan sát trong nhóm B/C đủ ngưỡng', '''
        SELECT n.tier,n.k,n.quarter,n.tender,n.buyer,n.price,n.qty,n.item_rows,n.specs,n.names,
        s.median_price,n.price/s.median_price price_median_ratio,n.example_line,
        r.product,r.model,r.maker,r.unit,r.origin,r.currency,r.spec
        FROM explore_notices n JOIN explore_stats s USING(tier,k,quarter)
        JOIN clean r ON r.line_no=n.example_line WHERE n.price=n.max_price AND n.buyer_variants=1
        ORDER BY n.tier,price_median_ratio DESC
        ''','Tên/cấu hình là một dòng ví dụ. Bảng 39b chứa mọi biến thể để rà soát, không tự chấp nhận nhóm C.')
        self.export('39b_review_variants','Các biến thể sản phẩm trong nhóm C', '''
        SELECT r.candidate_key k,r.quarter,r.product,r.spec,r.unit,r.price_source,count(*) item_rows,min(r.line_no) example_line
        FROM clean r JOIN explore_stats s ON s.tier='C_review_only' AND s.k=r.candidate_key AND s.quarter=r.quarter
        GROUP BY r.candidate_key,r.quarter,r.product,r.spec,r.unit,r.price_source ORDER BY item_rows DESC
        ''')
        self.export('39c_model_risks','Mã model dạng dải/wildcard không được tự gộp', '''
        SELECT model,model_flag,count(*) item_rows FROM clean WHERE model_flag<>'literal_candidate'
        GROUP BY model,model_flag ORDER BY item_rows DESC
        ''')

    def external_sources(self):
        self.external_manifest={}
        self.db.executescript('''
        CREATE TABLE notice_parties AS SELECT DISTINCT tender,buyer_id,supplier_id
          FROM clean WHERE tender<>'' AND buyer_id<>'' AND supplier_id<>'' AND supplier_members=1;
        CREATE INDEX ix_np ON notice_parties(tender,buyer_id,supplier_id);
        ''')
        if self.args.organizations:self.organizations()
        else:self.status.append(('Danh mục chủ đầu tư','NOT_PROVIDED','Có thể thêm --organizations; không ảnh hưởng phân tích thiết bị.'))
        if self.args.contracts:self.contracts()
        else:self.status.append(('Kết quả hợp đồng','NOT_PROVIDED','Có thể thêm --contracts; chưa thể kết luận về tiến độ.'))

    def organizations(self):
        self.db.execute('CREATE TABLE org_raw (hash TEXT PRIMARY KEY,org_code TEXT,name TEXT,tax_code TEXT,province_code TEXT,address TEXT,status TEXT,eff_date TEXT)')
        total=0
        for obj in read_records(self.args.organizations):
            total+=1
            vals=[norm(obj.get(k)) for k in ['orgCode','orgFullname','taxCode','officePro','officeAdd','status','effRoleDate']]
            self.db.execute('INSERT OR IGNORE INTO org_raw VALUES (?,?,?,?,?,?,?,?)',(digest(json.dumps(obj,sort_keys=True,ensure_ascii=False)),*vals))
            if total%5000==0:self.db.commit()
        self.db.executescript('''
        CREATE INDEX ix_oraw ON org_raw(org_code);
        CREATE TABLE org_unique AS SELECT org_code,min(name) name,min(tax_code) tax_code,min(province_code) province_code,
          min(address) address,min(status) status,min(eff_date) eff_date FROM org_raw WHERE org_code<>'' GROUP BY org_code HAVING count(*)=1;
        CREATE UNIQUE INDEX ix_org ON org_unique(org_code);
        ''')
        self.export('50_org_match','Bổ sung thông tin bên mua bằng LEFT JOIN', '''
        WITH b AS (SELECT buyer_id,min(buyer_name) raw_buyer_name,count(*) item_rows FROM clean GROUP BY buyer_id)
        SELECT b.*,o.name registry_name,o.tax_code,o.province_code,o.address,
        CASE WHEN b.buyer_id='' THEN 'missing_buyer_code' WHEN o.org_code IS NOT NULL THEN 'matched'
        WHEN EXISTS(SELECT 1 FROM org_raw r WHERE r.org_code=b.buyer_id) THEN 'registry_conflict' ELSE 'unmatched' END match_status
        FROM b LEFT JOIN org_unique o ON b.buyer_id=o.org_code ORDER BY item_rows DESC
        ''','Không tìm thấy danh mục vẫn giữ dòng thiết bị. province_code là địa chỉ đơn vị, không phải địa điểm giao hàng. effRoleDate không phải ngày thành lập.')
        self.export('51_org_conflicts','Mã đơn vị có nhiều bản ghi khác nhau', '''
        SELECT org_code,count(*) variants FROM org_raw WHERE org_code<>'' GROUP BY org_code HAVING count(*)>1 ORDER BY variants DESC
        ''','Chưa có quy tắc phiên bản cho danh mục nên không tự chọn một bản khi mâu thuẫn.')
        total_buyers=self.scalar("SELECT count(DISTINCT buyer_id) FROM clean WHERE buyer_id<>''")
        matched=self.scalar("SELECT count(DISTINCT r.buyer_id) FROM clean r JOIN org_unique o ON o.org_code=r.buyer_id")
        matched_rows=self.scalar("SELECT count(*) FROM clean r JOIN org_unique o ON o.org_code=r.buyer_id")
        self.external_manifest['organizations']={'input_records':total,'unique_buyers':total_buyers,'matched_buyers':matched,'matched_item_rows':matched_rows}
        self.status.append(('Danh mục chủ đầu tư','DONE',f'{matched}/{total_buyers} mã bên mua; {matched_rows} dòng được bổ sung.'))

    def contracts(self):
        self.db.create_function('vernum',1,version_number)
        fields=['contractCode','contractVersion','version','idNo','notifyNo','notifyVersion',
          'resultEbidVersion','investorCode','contractorCode','contractorName','status',
          'contractStatus','contractQualityPer','contractViolate','contractEnd','investField',
          'completePlanDate','completeRealityDate','contractSignDate','publicDate','updatedDate']
        self.db.execute('CREATE TABLE contract_raw (hash TEXT PRIMARY KEY,'+','.join('"'+k+'" TEXT' for k in fields)+',public_epoch REAL,updated_epoch REAL)')
        n=0
        for obj in read_records(self.args.contracts):
            n+=1
            vals=[]
            for k in fields:
                vals.append(dateval(obj.get(k)) if k in ['completePlanDate','completeRealityDate','contractSignDate'] else norm(obj.get(k)))
            row=[digest(json.dumps(obj,sort_keys=True,ensure_ascii=False)),*vals,epochval(obj.get('publicDate')),epochval(obj.get('updatedDate'))]
            self.db.execute('INSERT OR IGNORE INTO contract_raw VALUES ('+','.join('?' for _ in row)+')',row)
            if n%5000==0:self.db.commit()
        self.db.execute('CREATE INDEX ix_cr ON contract_raw(contractCode)')
        # Rank all records BEFORE status filtering: never resurrect an old version.
        self.db.executescript('''
        CREATE TABLE contract_ranked AS SELECT *,dense_rank() OVER(PARTITION BY contractCode ORDER BY
          vernum(contractVersion) DESC,vernum(version) DESC,public_epoch DESC,updated_epoch DESC) recency
          FROM contract_raw WHERE contractCode<>'';
        CREATE INDEX ix_ranked_contract ON contract_ranked(contractCode,recency);
        CREATE TABLE contract_latest AS SELECT * FROM contract_ranked r WHERE recency=1
          AND (SELECT count(*) FROM contract_ranked x WHERE x.contractCode=r.contractCode AND x.recency=1)=1;
        CREATE UNIQUE INDEX ix_cl ON contract_latest(contractCode);
        ''')
        self.export('60_contract_statuses','Mã trạng thái nguyên trạng: cần bảng giải mã', '''
        SELECT status,contractStatus,contractQualityPer,contractViolate,contractEnd,count(*) latest_candidates
        FROM contract_latest GROUP BY status,contractStatus,contractQualityPer,contractViolate,contractEnd
        ''','Chưa suy ra 00/01/02 nghĩa là tốt/xấu, hoàn thành hay vi phạm. --contracts-status chỉ lọc khi người chạy đã xác minh.')
        self.export('61_contract_versions','Hợp đồng có nhiều bản ghi/phiên bản', '''
        SELECT contractCode,count(*) distinct_records,count(DISTINCT contractVersion) contract_versions,
        count(DISTINCT version) report_versions,sum(recency=1) top_ties
        FROM contract_ranked GROUP BY contractCode HAVING count(*)>1 ORDER BY distinct_records DESC
        ''','Chọn ứng viên mới nhất theo contractVersion → version → publicDate → updatedDate; top_ties>1 bị loại. Cần xác minh quy tắc vòng đời trước khi công bố KPI.')
        self.db.execute('CREATE TABLE contract_selected AS SELECT * FROM contract_latest WHERE (? IS NULL OR status=?)',
                        (norm(self.args.contracts_status) if self.args.contracts_status else None, norm(self.args.contracts_status)))
        self.db.executescript('''
        CREATE TABLE contract_link AS SELECT c.*,
          CASE WHEN EXISTS(SELECT 1 FROM notice_parties p WHERE p.tender=c.notifyNo AND p.buyer_id=c.investorCode AND p.supplier_id=c.contractorCode)
            THEN 'exact_notice_buyer_supplier'
            WHEN EXISTS(SELECT 1 FROM notice_parties p WHERE p.tender=c.notifyNo AND p.buyer_id=c.investorCode)
            THEN 'notice_buyer_only_review'
            WHEN EXISTS(SELECT 1 FROM clean r WHERE r.tender=c.notifyNo) THEN 'notice_only_review'
            ELSE 'outside_or_unmatched' END link_status FROM contract_selected c;
        ''')
        self.export('62_contract_link_coverage','Độ phủ và độ chắc chắn liên kết hợp đồng', '''
        SELECT link_status,count(*) contracts,count(DISTINCT notifyNo) notices,
        sum(completePlanDate IS NOT NULL AND completeRealityDate IS NOT NULL) both_dates
        FROM contract_link GROUP BY link_status
        ''','Chỉ exact_notice_buyer_supplier dùng cho phân tích thực hiện y tế. HH không tự đồng nghĩa hàng y tế; không nối chỉ bằng tên.')
        self.export('63_contract_link_review','Các liên kết chưa đủ khóa', '''
        SELECT contractCode,notifyNo,investorCode,contractorCode,contractorName,link_status
        FROM contract_link WHERE link_status IN ('notice_buyer_only_review','notice_only_review') ORDER BY notifyNo
        ''')
        self.db.execute('''CREATE TABLE contract_performance AS
        SELECT *,CAST(julianday(completeRealityDate)-julianday(completePlanDate) AS INTEGER) delay_days,
          CAST(julianday(substr(publicDate,1,10))-julianday(completeRealityDate) AS INTEGER) reporting_lag_days,
          CASE WHEN completePlanDate IS NULL OR completeRealityDate IS NULL THEN 'missing_dates'
            WHEN completeRealityDate>? THEN 'future_actual'
            WHEN contractSignDate IS NOT NULL AND (completeRealityDate<contractSignDate OR completePlanDate<contractSignDate) THEN 'date_order_error'
            ELSE 'dates_usable_provisional' END date_status
        FROM contract_link WHERE link_status='exact_notice_buyer_supplier' ''',(self.args.as_of,))
        self.export('64_contract_performance','Một dòng mỗi hợp đồng ứng viên nối chắc chắn', '''
        SELECT contractCode,contractVersion,version,notifyNo,investorCode,contractorCode,status,contractStatus,
        completePlanDate,completeRealityDate,contractSignDate,delay_days,reporting_lag_days,date_status,
        contractQualityPer,contractViolate FROM contract_performance ORDER BY delay_days DESC
        ''','Trễ so với kế hoạch trong bản đang chọn, có thể là kế hoạch đã điều chỉnh. Thiếu ngày không tính là chậm. Thống kê provisional đến khi xác minh nghĩa trạng thái/phiên bản.')
        self.export('65_supplier_delivery','Tiến độ theo nhà cung cấp: có mẫu số và cỡ mẫu', '''
        SELECT contractorCode,substr(completePlanDate,1,4) plan_year,count(*) linked_contracts,
          sum(date_status='dates_usable_provisional') usable_contracts,
          sum(date_status='dates_usable_provisional' AND delay_days>0) late_contracts,
          100.0*sum(date_status='dates_usable_provisional' AND delay_days>0)/NULLIF(sum(date_status='dates_usable_provisional'),0) late_pct,
          avg(CASE WHEN date_status='dates_usable_provisional' THEN delay_days END) mean_delay_days
        FROM contract_performance GROUP BY contractorCode,plan_year ORDER BY usable_contracts DESC,late_pct DESC
        ''','Không đánh giá xấu nhà cung cấp chỉ dựa trên 1–2 hợp đồng; so sánh cùng kỳ và loại công việc. Đây là tập được công bố/nối được, không phải toàn bộ hợp đồng.')
        self.export('66_delay_distribution','Phân bố độ trễ hợp đồng nối được', '''
        SELECT delay_days,count(*) contracts FROM contract_performance WHERE date_status='dates_usable_provisional'
        GROUP BY delay_days ORDER BY delay_days
        ''')
        # Separate aggregated contract facts and purchase facts: never multiply line values.
        self.export('67_dependence_delivery','Phụ thuộc nhà cung cấp × tiến độ: ghép sau tổng hợp', '''
        WITH c AS (SELECT investorCode,contractorCode,count(*) linked_contracts,
          sum(date_status='dates_usable_provisional') usable_contracts,
          sum(date_status='dates_usable_provisional' AND delay_days>0) late_contracts
          FROM contract_performance GROUP BY investorCode,contractorCode),
        b AS (SELECT *,v/sum(v) OVER(PARTITION BY buyer,currency) share FROM buyer_supplier)
        SELECT b.buyer,b.supplier,b.currency,b.v observed_value,b.share buyer_share,
          c.linked_contracts,c.usable_contracts,c.late_contracts,100.0*c.late_contracts/NULLIF(c.usable_contracts,0) late_pct
        FROM b JOIN c ON b.buyer='id:'||c.investorCode AND b.supplier='id:'||c.contractorCode
        ORDER BY b.v DESC
        ''','Toàn giai đoạn quan sát ở mỗi nguồn, có thể khác nhau. Không suy ra phụ thuộc gây chậm; xác minh phạm vi và tối thiểu 5 hợp đồng có ngày trước khi ưu tiên kiểm tra.')
        total_notices=self.scalar("SELECT count(DISTINCT tender) FROM clean WHERE tender<>''")
        matched_notices=self.scalar('SELECT count(DISTINCT notifyNo) FROM contract_performance')
        eligible=self.scalar("SELECT count(*) FROM contract_performance WHERE date_status='dates_usable_provisional'")
        self.external_manifest['contracts']={'input_records':n,'distinct_raw_records':self.scalar('SELECT count(*) FROM contract_raw'),
          'latest_candidates':self.scalar('SELECT count(*) FROM contract_latest'),
          'selected_candidates':self.scalar('SELECT count(*) FROM contract_selected'),
          'matched_contracts':self.scalar('SELECT count(*) FROM contract_performance'),
          'matched_notices':matched_notices,'equipment_notices':total_notices,'usable_dates_provisional':eligible,
          'missing_contract_code':self.scalar("SELECT count(*) FROM contract_raw WHERE contractCode=''"),
          'as_of':self.args.as_of,'status_filter':self.args.contracts_status}
        self.status.append(('Kết quả hợp đồng','PROVISIONAL',f'{matched_notices}/{total_notices} thông báo nối đủ 3 khóa; {eligible} hợp đồng có ngày dùng được.'))

    def reports(self):
        self.findings=[]
        cards=[]
        def add(title,evidence,meaning,action,confidence):
            cards.append({'title':title,'evidence':evidence,'meaning':meaning,'next_step':action,'confidence':confidence})
        n=self.count['analysis_rows']
        dates=self.db.execute("SELECT min(decision_date),max(decision_date),count(DISTINCT NULLIF(tender,'')) FROM clean").fetchone()
        bid=self.scalar('SELECT count(bid_price) FROM clean')
        selected=self.scalar('SELECT count(price) FROM clean')
        fallback=self.scalar("SELECT count(*) FROM clean WHERE price_source='donGia_fallback'")
        conflicts=self.scalar("SELECT count(*) FROM clean WHERE price_source='conflict_excluded'")
        add('Độ phủ giá và ảnh hưởng của lựa chọn trường',
          f'{bid:,}/{n:,} dòng có giá bid; {selected:,} dòng có giá được chọn; {fallback:,} dòng dùng donGia bổ sung; {conflicts:,} dòng hai giá mâu thuẫn bị loại khỏi phân tích giá.',
          'Độ phủ thấp hoặc lệch theo năm có thể làm sai so sánh giá trị và xếp hạng nhà cung cấp.',
          'Đọc 07, 08, 15 và 25; xác minh cùng nghĩa/VAT/tiền tệ trước khi dùng tổng fallback làm KPI.','Đếm dữ liệu thực; ý nghĩa tiền tệ chưa xác minh')
        for year,total,priced in self.db.execute('SELECT year,count(*),count(value_proxy) FROM clean GROUP BY year ORDER BY year'):
            if priced/total<0.8:
                add(f'Độ phủ giá trị thấp ở năm {year}',f'{priced:,}/{total:,} dòng ({priced/total:.1%}) có giá và lượng dương.',
                    'Phần được tính có thể khác cơ cấu phần bị thiếu; không suy rộng tổng giá trị.',
                    'Kiểm tra nguồn giá và trường lượng theo nhóm bên mua/sản phẩm.','Cảnh báo coverage')
        a=self.scalar('SELECT count(*) FROM peer_stats')
        tier_counts=dict(self.db.execute('SELECT tier,count(*) FROM explore_stats GROUP BY tier'))
        add('Khả năng so sánh sản phẩm',f'A nghiêm ngặt: {a:,} nhóm; B cùng cấu hình: {tier_counts.get("B_same_spec",0):,}; C ứng viên: {tier_counts.get("C_review_only",0):,}.',
            'Nhóm C mở rộng phạm vi khám phá nhưng chưa xác nhận tương đương kỹ thuật. Các tầng chồng lấp, không cộng số nhóm.',
            'Đọc 30, 37, 39 và 39b; duyệt danh mục sản phẩm chuẩn trước khi công bố chênh lệch giá.','Phân tầng bằng chứng')
        top=self.db.execute('''SELECT s.notices,s.buyers,s.max_price/s.min_price,r.product,r.model
          FROM peer_stats s JOIN clean r ON r.line_no=s.example_line ORDER BY s.max_price/s.min_price DESC LIMIT 1''').fetchone()
        if top:
            add('Ưu tiên rà soát giá trong nhóm A',f'{top[3]} — model {top[4]}: max/min {top[2]:.2f} lần; {top[0]} thông báo, {top[1]} bên mua.',
                'Đây là khoảng giá quan sát của nhóm khớp nghiêm ngặt; chưa chứng minh bên nào mua đắt.',
                'Đối chiếu VAT, gói giao hàng, đóng gói và lịch mua; không suy ra tiết kiệm từ max/min.','Nhóm A, cần kiểm chứng hồ sơ')
        # Exact global count, not count of a truncated CSV preview.
        dep=self.scalar('SELECT count(*) FROM dependence WHERE notices>=5 AND price_coverage>=0.8 AND top1_share>=0.8')
        denom=self.scalar('SELECT count(*) FROM dependence WHERE notices>=5 AND price_coverage>=0.8')
        add('Sàng lọc phụ thuộc nhà cung cấp theo bên mua–năm',f'{dep:,}/{denom:,} nhóm bên mua–năm–tiền tệ đủ ≥5 thông báo và coverage giá ≥80% có top1 ≥80%.',
            'Gợi ý nơi cần kiểm tra khả năng thay thế nguồn cung; có thể phản ánh chuyên môn hóa chứ không phải độc quyền.',
            'Bảng 26 và 27: so độ ổn định theo năm/nguồn giá, sau đó ghép tiến độ hợp đồng.','Thăm dò; ngưỡng sàng lọc không phải chuẩn pháp lý')
        countries=dict(self.db.execute('SELECT country_status,count(*) FROM clean GROUP BY country_status'))
        add('Xuất xứ cần chuẩn hóa có kiểm soát',json.dumps(countries,ensure_ascii=False),
            'Trường xuất xứ trộn tên hãng/nước có thể làm sai tỷ trọng theo quốc gia.',
            'Duyệt bảng 17, giữ nhóm unresolved; không xem mọi nhãn ngoài Việt Nam là nhập khẩu.','Exact alias khác với composite candidate')
        fractional=self.scalar('SELECT count(*) FROM clean WHERE bidders IS NOT NULL AND abs(bidders-round(bidders))>0.00000001')
        add('Chưa đủ cơ sở đếm nhà thầu thực tế',f'{fractional:,}/{n:,} dòng có giá trị số nhà thầu không nguyên.',
            'Có thể là chỉ số tổng hợp; không tự làm tròn thành số người dự thầu.',
            'Xác minh định nghĩa trường trước khi dùng mô-đun cạnh tranh.','Giới hạn dữ liệu')
        if 'contracts' in self.external_manifest:
            m=self.external_manifest['contracts']
            add('Khả năng mở rộng sang thực hiện hợp đồng',json.dumps(m,ensure_ascii=False),
                'Chỉ tập nối đúng thông báo + bên mua + nhà cung cấp mới gắn với nguồn thiết bị. Nguồn hợp đồng có thể thiên lệch công bố.',
                'Kiểm tra 60–67 và giải mã trạng thái/phiên bản. Không coi thiếu ngày thực tế là chậm.','Kết quả provisional')
        else:
            add('Chưa có kết quả thực hiện hợp đồng','Chưa truyền --contracts.',
                'Không thể suy ra giao hàng đúng hạn từ dữ liệu dòng hàng hiện tại.',
                'Bổ sung JSONL hợp đồng để đo coverage nối trước, rồi đánh giá tiến độ.','Chưa có dữ liệu')
        if 'organizations' in self.external_manifest:
            add('Độ phủ danh mục chủ đầu tư',json.dumps(self.external_manifest['organizations'],ensure_ascii=False),
                'Danh mục chỉ làm giàu thông tin; không thay đổi số dòng mua sắm.',
                'Giữ bên mua chưa khớp, rà mã mâu thuẫn ở bảng 51; mã địa bàn cần bảng giải mã.','LEFT JOIN, không làm mất dữ liệu')
        caveats=[
          'Đây là khám phá dữ liệu crawl, không chứng minh full coverage hoặc kết luận nhân quả/gian lận.',
          'V2: fallback donGia là kịch bản thăm dò. Mặc định nhóm so sánh giá tách price_family; --confirm-price-equivalence chỉ dùng sau xác minh.',
          'Mọi value_proxy là giá chọn × lượng dương, không mặc định VND/thanh toán/giá hợp đồng. Tổng và tỷ trọng kết hợp hai nguồn giá cần đọc bảng độ nhạy.',
          'Tầng A/B/C chồng lấp. C khác cấu hình chỉ để rà soát, không định lượng tiết kiệm hay kết luận mua đắt.',
          'chungLoai chỉ được lưu nguyên trạng, không tự coi là danh mục. Bảng category trống là thiếu nguồn phân loại, không phải lỗi chạy.',
          'Các bảng xuất từ SQLite đầy đủ trên máy. Gói gửi lại ghi rõ số dòng đầy đủ và số dòng trích; top không phải mẫu ngẫu nhiên.',
          'Danh mục tổ chức hiện tại không tự đại diện cho địa chỉ/trạng thái lịch sử. effRoleDate không phải ngày thành lập.',
          'Hợp đồng chọn ứng viên mới nhất theo contractVersion/version/publicDate/updatedDate; chưa giải mã trạng thái nên KPI tiến độ là provisional.',
          'Một hợp đồng đếm một lần; thiết bị và hợp đồng tổng hợp riêng. Không nhân giá trị dòng hàng khi một thông báo có nhiều hợp đồng.',
          'Tháng biên hoặc năm chưa đủ không so trực tiếp với toàn kỳ; coverage và cơ cấu mua ảnh hưởng biến động.'
        ]
        if self.args.limit:caveats.insert(0,'ĐANG CHẠY MẪU ĐẦU FILE --limit, không suy rộng ra toàn bộ.')
        if getattr(self,'resume_metadata_incomplete',False):
            caveats.insert(0,'Chạy tiếp từ v2 không có checkpoint nhập liệu: không khôi phục được giới hạn dòng ban đầu, profile trường gốc và thống kê parse/trùng đầu vào. Các bảng phân tích được tính trên toàn bộ dòng hiện có trong SQLite, không khẳng định là toàn bộ JSONL.')
        manifest={'version':VERSION,'python':sys.version,'sqlite':sqlite3.sqlite_version,
          'source':self.source,'counts':dict(self.count),'parse_failures':dict(self.parsefail),
          'resolved_mapping':[{'canonical':k,'source':v,'matched_rows':c} for (k,v),c in sorted(self.mapping.items())],
          'config':self.aliases,'arguments':vars(self.args),'modules':self.status,'external_sources':self.external_manifest,
          'tier_counts':{'A_strict':a,**tier_counts}}
        def writejson(name,obj):
            (self.out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
        writejson('run_manifest.json',manifest)
        writejson('schema_profile.json',[{'field':k,**v} for k,v in sorted(self.profile.items())])
        writejson('mapping_used.json',self.aliases)
        writejson('insights.json',cards)
        md=[f'# Phân tích EGP v{VERSION}',f'{n:,} dòng; {dates[2]:,} mã thông báo; ngày quyết định {dates[0]} → {dates[1]}.','']
        for c in cards:
            md += ['## '+c['title'],'- Bằng chứng: '+c['evidence'],'- Ý nghĩa: '+c['meaning'],
              '- Việc tiếp theo: '+c['next_step'],'- Mức kết luận: '+c['confidence'],'']
        md += ['## Giới hạn',*['- '+s for s in caveats], '', '## Các bảng đầy đủ trên máy',
               *[f"- {t['file']}: {t['title']} ({t['rows']:,} dòng). {t['note']}" for t in self.tables]]
        (self.out/'INSIGHTS.md').write_text('\n'.join(md),encoding='utf-8')
        def esc(v):return html.escape('' if v is None else str(v))
        def table(headers,rows):
            return '<div class="scroll"><table><tr>'+''.join('<th>'+esc(v)+'</th>' for v in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in r)+'</tr>' for r in rows)+'</table></div>'
        parts=['<!doctype html><html lang="vi"><meta charset="utf-8"><title>EGP v2 — Phân tích</title><style>body{font:15px/1.6 system-ui;margin:40px auto;max-width:1200px;padding:0 24px;color:#18394b;background:#f6f9fb}section{background:white;padding:20px;margin:20px 0;border:1px solid #dbe4eb}h1,h2{color:#125473}.scroll{overflow:auto}td,th{padding:8px;border:1px solid #ddd;text-align:left;max-width:440px;overflow-wrap:anywhere}table{border-collapse:collapse;font-size:13px}a{color:#036a9f}</style>',
          '<h1>Phân tích mua sắm công — v2</h1><p>'+esc(md[1])+'</p>',
          '<p>Bản đầy đủ: CSV trong tables/. Bản GOI_GUI_LAI.zip: kiểm tra package_manifest.json để biết bảng nào bị trích. Không suy rộng từ top mẫu.</p>']
        for c in cards:
            parts.append('<section><h2>'+esc(c['title'])+'</h2><p><b>Bằng chứng:</b> '+esc(c['evidence'])+'</p><p>'+esc(c['meaning'])+'</p><p><b>Tiếp theo:</b> '+esc(c['next_step'])+'</p><small>'+esc(c['confidence'])+'</small></section>')
        parts+=['<h2>Giới hạn</h2><ul>'+''.join('<li>'+esc(s)+'</li>' for s in caveats)+'</ul>',table(['Mô-đun','Trạng thái','Ghi chú'],self.status)]
        for t in self.tables:
            parts+=['<section><h2>'+esc(t['title'])+'</h2><a href="tables/'+t['file']+'">'+t['file']+'</a> — '+str(t['rows'])+' dòng đầy đủ<p>'+esc(t['note'])+'</p>'+table(t['columns'],t['preview'])+'</section>']
        parts.append('</html>')
        (self.out/'BAO_CAO.html').write_text('\n'.join(parts),encoding='utf-8')
        self.db.commit(); self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)'); self.db.close()
        package=[]
        # Complete small tables and essential coverage summaries. Explicitly marked top slices otherwise.
        with zipfile.ZipFile(self.out/'GOI_GUI_LAI.zip','w',zipfile.ZIP_DEFLATED) as z:
            for f in ['BAO_CAO.html','INSIGHTS.md','insights.json','run_manifest.json','schema_profile.json','mapping_used.json']:
                z.write(self.out/f,f)
            for t in self.tables:
                path=self.csvdir/t['file']
                full=(t['rows']<=3000 and path.stat().st_size<=5_000_000)
                if full:
                    z.write(path,'tables/'+t['file']); copied=t['rows']
                else:
                    buf=io.StringIO(newline='');w=csv.writer(buf);copied=0
                    with path.open(encoding='utf-8-sig',newline='') as f:
                        reader=csv.reader(f);w.writerow(next(reader))
                        for row in reader:
                            if copied>=500:break
                            w.writerow(row);copied+=1
                    z.writestr('tables/'+t['file'],'\ufeff'+buf.getvalue())
                package.append({'file':t['file'],'full_rows':t['rows'],'included_rows':copied,'complete':full,'selection':'ALL' if full else 'FIRST_500_IN_TABLE_ORDER'})
            z.writestr('package_manifest.json',json.dumps(package,ensure_ascii=False,indent=2))
        print(f'\nXONG: {self.out}\nMo BAO_CAO.html hoac INSIGHTS.md. Gui lai GOI_GUI_LAI.zip.',flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('input',nargs='?',help='Duong dan JSONL hoac JSONL.GZ')
    p.add_argument('--out',help='Thu muc output MOI')
    p.add_argument('--resume',metavar='DIR',help='Tiep tuc tu 37b bang SQLite trong thu muc ket qua v2')
    p.add_argument('--limit',type=int,default=0,help='0=toan bo; so dong vat ly toi da khi chay thu')
    p.add_argument('--config',help='JSON mapping: canonical -> field hoac list field')
    p.add_argument('--write-config',metavar='PATH',help='Ghi mapping mau va thoat')
    p.add_argument('--number-format',choices=['strict','vn','en'],default='strict')
    p.add_argument('--confirm-bidders-package-count',action='store_true')
    p.add_argument('--confirm-package-values',action='store_true')
    p.add_argument('--price-mode',choices=['fallback','bid-only'],default='fallback')
    p.add_argument('--confirm-price-equivalence',action='store_true')
    p.add_argument('--contracts',help='JSONL/JSON ket qua thuc hien hop dong (tuy chon)')
    p.add_argument('--organizations',help='JSONL/JSON danh muc chu dau tu (tuy chon)')
    p.add_argument('--contracts-status',help='Ma status ban ghi hieu luc da duoc xac minh, khong tu suy doan')
    p.add_argument('--as-of',default=dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date().isoformat())
    args=p.parse_args()
    try:
        dt.date.fromisoformat(args.as_of)
    except ValueError:
        p.error('--as-of can YYYY-MM-DD')
    for optional_path in [args.contracts,args.organizations]:
        if optional_path and not Path(optional_path).is_file():
            p.error('Khong tim thay file nguon phu: '+optional_path)
    if args.write_config:
        dest=Path(args.write_config)
        with dest.open('x',encoding='utf-8') as f:
            json.dump(ALIASES,f,ensure_ascii=False,indent=2)
        print('Da tao '+str(dest)); return
    if args.resume and args.out:
        p.error('--resume dung thu muc cu; khong ket hop --out')
    if not args.input and not args.resume:
        p.error('Can duong dan file JSONL. Vi du: py analyze_egp.py "D:\\data\\raw.jsonl"')
    if args.limit<0:
        p.error('--limit phai >=0')
    if args.input and not Path(args.input).is_file():
        p.error('Khong tim thay file: '+args.input)
    if sqlite3.sqlite_version_info<(3,25,0):
        p.error('Can SQLite >=3.25 (di kem Python 3.10+ thong thuong).')
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8',errors='replace')
    start=time.time()
    a=AnalyzerV2(args)
    if args.resume:
        a.resume_37b()
        print(f'Tong thoi gian tiep tuc: {time.time()-start:.1f}s')
        return
    print('Doc JSONL theo dong, luu SQLite tren dia...',flush=True)
    a.ingest()
    if not a.count['analysis_rows']:
        raise ValueError('Khong con dong hop le de phan tich. Xem bad_lines.csv; kiem tra moi dong la mot ban ghi.')
    a.save_ingest_checkpoint()
    a.quality(); a.overview(); a.concentration(); a.prices(); a.package_modules(); a.extended_analysis(); a.external_sources(); a.reports()
    print(f'Tong thoi gian: {time.time()-start:.1f}s')


if __name__=='__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nDa dung. Giu thu muc ket qua. Neu da den 37b, dung --resume THU_MUC de tiep tuc.',file=sys.stderr)
        sys.exit(130)
    except Exception as exc:
        print(f'\nLOI: {type(exc).__name__}: {exc}\nGiu lai thong bao nay de sua loi. Thu muc dang chay co the chua hoan tat.',file=sys.stderr)
        sys.exit(1)
