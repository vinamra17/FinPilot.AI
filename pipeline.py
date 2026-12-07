"""Local, single-worker financial event pipeline. All demo data is synthetic."""
import sqlite3
import csv
import io
import time
import uuid
import random
from datetime import date, timedelta


def connect(path='finpilot.db'):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript('''
    CREATE TABLE IF NOT EXISTS members(id TEXT PRIMARY KEY, consent INTEGER NOT NULL CHECK(consent IN (0,1)));
    CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, member TEXT NOT NULL REFERENCES members(id), day TEXT, category TEXT, cents INTEGER, kind TEXT, status TEXT DEFAULT 'queued', attempts INTEGER DEFAULT 0, error TEXT, created REAL, finished REAL);
    CREATE TABLE IF NOT EXISTS transactions(id TEXT PRIMARY KEY REFERENCES events(id), member TEXT REFERENCES members(id), day TEXT, category TEXT, cents INTEGER, kind TEXT);
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, action TEXT, count INTEGER, created REAL);
    CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, batch_size INTEGER, processed INTEGER, seconds REAL);
    CREATE INDEX IF NOT EXISTS queue_idx ON events(status,created);
    ''')
    return db


def log(db, action, count=1):
    db.execute('INSERT INTO audit(action,count,created) VALUES(?,?,?)',(action,count,time.time()))


def member(db, consent=True):
    token = uuid.uuid4().hex[:16]
    with db:
        db.execute('INSERT INTO members VALUES(?,?)',(token,int(consent)))
    return token


def consent(db, token, allowed):
    with db:
        db.execute('UPDATE members SET consent=? WHERE id=?',(int(allowed),token))
        if not allowed:
            db.execute('DELETE FROM transactions WHERE member=?',(token,))
            db.execute("UPDATE events SET status='blocked', day=NULL, category=NULL, cents=NULL, kind=NULL,error='Consent revoked' WHERE member=?",(token,))
        log(db,'consent updated')


def enqueue(db, rows):
    counts = {'queued':0,'duplicate':0,'rejected':0}
    with db:
        for row in rows:
            # Allowlist only: names, email, account numbers and free text are never stored.
            token = str(row.get('member',''))
            m = db.execute('SELECT consent FROM members WHERE id=?',(token,)).fetchone()
            if not m or not m[0]:
                counts['rejected'] += 1
                continue
            try:
                event_id = str(uuid.UUID(str(row['id'])))
                day = date.fromisoformat(str(row['day'])).isoformat()
                category = str(row['category']).lower().strip()
                if category not in ['food','housing','transport','shopping','utilities','salary','other']:
                    raise ValueError('category')
                cents = int(row['cents'])
                if not 0 < cents <= 100000000 or str(row['kind']) not in ('income','expense'):
                    raise ValueError('amount or kind')
            except (ValueError,KeyError,TypeError,OverflowError):
                counts['rejected'] += 1
                continue
            cur = db.execute('INSERT OR IGNORE INTO events(id,member,day,category,cents,kind,created) VALUES(?,?,?,?,?,?,?)',(event_id,token,day,category,cents,row['kind'],time.time()))
            counts['queued' if cur.rowcount else 'duplicate'] += 1
        for key in counts:
            log(db,key,counts[key])
    return counts


def process(db, batch_size=100, simulate_failure=False):
    start = time.perf_counter()
    rows = db.execute("SELECT * FROM events WHERE status='queued' ORDER BY created LIMIT ?",(max(1,int(batch_size)),)).fetchall()
    with db:
        for row in rows:
            event_id = row['id']
            for attempt in range(3):
                try:
                    if simulate_failure:
                        raise RuntimeError('Simulated transient failure')
                    if not db.execute('SELECT consent FROM members WHERE id=?',(row['member'],)).fetchone()[0]:
                        db.execute("UPDATE events SET status='blocked' WHERE id=?",(event_id,))
                        break
                    db.execute('INSERT OR IGNORE INTO transactions VALUES(?,?,?,?,?,?)',tuple(row[k] for k in ['id','member','day','category','cents','kind']))
                    db.execute("UPDATE events SET status='processed',attempts=attempts+1,error=NULL,finished=? WHERE id=?",(time.time(),event_id))
                    break
                except RuntimeError:
                    db.execute('UPDATE events SET attempts=attempts+1 WHERE id=?',(event_id,))
                    if attempt == 2:
                        db.execute("UPDATE events SET status='failed',error='Simulated transient failure' WHERE id=?",(event_id,))
                    else:
                        time.sleep(.01 * 2**attempt)
        elapsed = time.perf_counter()-start
        db.execute('INSERT INTO runs(batch_size,processed,seconds) VALUES(?,?,?)',(batch_size,len(rows),elapsed))
        log(db,'batch attempted',len(rows))
    return len(rows)


def replay(db):
    with db:
        cur=db.execute("UPDATE events SET status='queued',error=NULL WHERE status='failed' AND member IN (SELECT id FROM members WHERE consent=1)")
        log(db,'replayed',cur.rowcount)
    return cur.rowcount


def demo(db, n=300):
    tokens=[member(db) for _ in range(8)]
    rng=random.Random(42)
    rows=[]
    for i in range(n):
        category=rng.choice(['food','housing','transport','shopping','utilities','salary'])
        rows.append(dict(id=str(uuid.uuid4()),member=rng.choice(tokens),day=str(date.today()-timedelta(days=rng.randrange(180))),category=category,cents=rng.randrange(1000,25000) if category!='salary' else rng.randrange(80000,250000),kind='income' if category=='salary' else 'expense'))
    return enqueue(db,rows)


def aggregate_export(db):
    # Suppress groups with fewer than 3 distinct consenting members; not a formal anonymity guarantee.
    rows=db.execute('''SELECT substr(t.day,1,7) AS month,t.category,t.kind,COUNT(*) AS events,SUM(t.cents)/100.0 AS total FROM transactions t JOIN members m ON t.member=m.id WHERE m.consent=1 GROUP BY month,t.category,t.kind HAVING COUNT(DISTINCT t.member)>=3 ORDER BY month,category''').fetchall()
    output=io.StringIO(); writer=csv.writer(output)
    writer.writerow(['month','category','kind','events','total_usd']); writer.writerows(rows)
    return output.getvalue()
