from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import sqlite3, json, re, uuid, shutil, fitz, csv, io
from datetime import datetime

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
UPLOADS = DATA / "uploads"
DATA.mkdir(exist_ok=True); UPLOADS.mkdir(exist_ok=True)
DB = DATA / "workbench.sqlite3"
app = FastAPI(title="GSET Master Automation Workbench", version="1.5.0")

def conn():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    return c

def init():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS papers(
          id TEXT PRIMARY KEY, subject_code TEXT, subject_name TEXT, exam_session TEXT,
          paper_type TEXT, question_pdf TEXT, key_pdf TEXT, syllabus_pdf TEXT,
          created_at TEXT, status TEXT DEFAULT 'Draft'
        );
        CREATE TABLE IF NOT EXISTS questions(
          id TEXT PRIMARY KEY, paper_id TEXT, qno TEXT, question TEXT,
          option_a TEXT, option_b TEXT, option_c TEXT, option_d TEXT,
          official_answer TEXT, extracted_answer TEXT, syllabus_unit TEXT,
          source_file TEXT, source_page INTEGER, confidence REAL DEFAULT 0,
          review_flag INTEGER DEFAULT 1, review_note TEXT DEFAULT 'Needs verification',
          approved INTEGER DEFAULT 0,
          FOREIGN KEY(paper_id) REFERENCES papers(id)
        );
        CREATE TABLE IF NOT EXISTS syllabus_units(
          id TEXT PRIMARY KEY, paper_id TEXT, unit_name TEXT, description TEXT
        );
        CREATE TABLE IF NOT EXISTS documents(
          id TEXT PRIMARY KEY, paper_id TEXT, kind TEXT, original_name TEXT,
          stored_name TEXT, exam_session TEXT, uploaded_at TEXT,
          FOREIGN KEY(paper_id) REFERENCES papers(id)
        );
        """)
init()

def pdf_text(path):
    doc = fitz.open(path)
    pages = []
    for i, page in enumerate(doc):
        pages.append((i+1, page.get_text("text") or ""))
    return pages

def parse_candidates(path):
    candidates=[]
    for page_no, text in pdf_text(path):
        lines=[re.sub(r'\s+',' ',x).strip() for x in text.splitlines() if x.strip()]
        # Conservative question-start heuristic; preserve the original text as a candidate.
        starts=[]
        for i,line in enumerate(lines):
            m=re.match(r'^(?:Q(?:uestion)?\s*)?(\d{1,3})\s*[\).:]\s*(.+)$', line, re.I)
            if m: starts.append((i,m.group(1)))
        for j,(idx,qno) in enumerate(starts):
            end=starts[j+1][0] if j+1<len(starts) else len(lines)
            chunk=lines[idx:end]
            stem=chunk[0]
            stem=re.sub(r'^(?:Q(?:uestion)?\s*)?\d{1,3}\s*[\).:]\s*','',stem,flags=re.I)
            opts={"A":"","B":"","C":"","D":""}
            body=[]
            for ln in chunk[1:]:
                om=re.match(r'^\(?([A-D])\)?\s*[\).:]\s*(.*)$',ln,re.I)
                if om: opts[om.group(1).upper()]=om.group(2)
                else: body.append(ln)
            question=" ".join([stem]+body).strip()
            candidates.append({
              "qno":qno,"question":question,"option_a":opts["A"],"option_b":opts["B"],
              "option_c":opts["C"],"option_d":opts["D"],"source_page":page_no,
              "confidence":0.55 if question else 0.1,
              "review_flag":1,"review_note":"Auto-extracted draft; verify against source PDF."
            })
    return candidates

@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE/"static/index.html").read_text(encoding="utf-8")

@app.get("/api/health")
def health():
    return {"status":"ok","version":"1.0.0","database":str(DB)}

@app.get("/api/papers")
def papers():
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT * FROM papers ORDER BY created_at DESC")]

@app.post("/api/papers")
def create_paper(subject_code: str=Form(...), subject_name: str=Form(...),
                 exam_session: str=Form(""), paper_type: str=Form("Paper-II")):
    pid=str(uuid.uuid4())
    with conn() as c:
        c.execute("INSERT INTO papers(id,subject_code,subject_name,exam_session,paper_type,created_at) VALUES(?,?,?,?,?,?)",
                  (pid,subject_code,subject_name,exam_session,paper_type,datetime.utcnow().isoformat()))
    return {"id":pid,"message":"Workspace created"}

@app.post("/api/papers/{pid}/upload/{kind}")
async def upload_pdf(pid: str, kind: str, file: UploadFile=File(...)):
    if kind not in ("question","key","syllabus"): raise HTTPException(400,"kind must be question, key, or syllabus")
    if not file.filename.lower().endswith(".pdf"): raise HTTPException(400,"Please upload a PDF file")
    with conn() as c:
        if not c.execute("SELECT id FROM papers WHERE id=?",(pid,)).fetchone(): raise HTTPException(404,"Paper not found")
    safe=f"{pid}_{kind}_{Path(file.filename).name}"
    dest=UPLOADS/safe
    with dest.open("wb") as out: shutil.copyfileobj(file.file,out)
    with conn() as c:
        c.execute(f"UPDATE papers SET {kind}_pdf=? WHERE id=?",(safe,pid))
    return {"filename":file.filename,"stored":safe,"kind":kind}


def _filename_parts(filename: str):
    name=Path(filename).stem.lower()
    # Strip common duplicate suffixes, e.g. "paper (1)".
    base=re.sub(r"\s*\(\d+\)$","",name).strip()
    return name, base

def detect_paper_type(text: str, filename: str) -> str:
    _, base = _filename_parts(filename)
    # GSET legacy filename token p3 followed by subject code 04: e.g. dec02p304.
    m = re.search(r"p([123])0?4$", base, re.I)
    if m:
        return f"Paper-{['I','II','III'][int(m.group(1))-1]}"
    # Recognize explicit paper labels in the PDF text.
    t = text[:12000].lower()
    m = re.search(r"\bpaper\s*[- ]?\s*(i{1,3}|[123])\b", t)
    if m:
        token=m.group(1).upper()
        num={"I":1,"II":2,"III":3}.get(token, int(token) if token.isdigit() else 2)
        return f"Paper-{['I','II','III'][num-1]}"
    return "Paper not identified"

def detect_session(text: str, filename: str) -> str:
    name, base = _filename_parts(filename)
    month_patterns = [
        ("January", r"jan(?:uary)?|ja"), ("February", r"feb(?:ruary)?"),
        ("March", r"mar(?:ch)?"), ("April", r"apr(?:il)?"),
        ("May", r"may"), ("June", r"jun(?:e)?"), ("July", r"jul(?:y)?|jy"),
        ("August", r"aug(?:ust)?"), ("September", r"sept?(?:ember)?"),
        ("October", r"oct(?:ober)?"), ("November", r"nov(?:ember)?"),
        ("December", r"dec(?:ember)?")
    ]
    # GSET compact filenames: dec02p304, dec0204, aug17p304, sept1604, jy0604.
    for month, pat in month_patterns:
        m=re.match(r"^("+pat+r")[_\-\s]*(\d{2})(?:p[123])?(?:04)?$",base,re.I)
        if m:
            yy=int(m.group(2))
            year=2000+yy if yy<=49 else 1900+yy
            return f"{month} {year}"
        # Full year names, e.g. December 2024.
        m=re.match(r"^("+pat+r")[_\-\s]*((?:19|20)\d{2})",base,re.I)
        if m:
            return f"{month} {m.group(2)}"
    # Fall back to the PDF's first pages for explicit month/year text.
    source=(text[:10000]+" "+filename).upper()
    for month, pat in month_patterns:
        m=re.search(r"\b"+pat.upper()+r"\s+((?:19|20)\d{2})\b",source)
        if m:
            return f"{month} {m.group(1)}"
    return "Session not identified"

def classify_pdf(filename: str, text: str, paired_key: bool=False) -> str:
    n, base = _filename_parts(filename)
    t=text[:20000].lower()
    if base in {"04","04 syllabus","life science syllabus","syllabus 04"} or "syllabus" in n:
        return "syllabus"
    if any(x in t[:7000] for x in ["final answer key","provisional answer key","answer key"]) or any(x in n for x in ["anskey","answerkey","answer_key","finalkey","final_key"]):
        return "key"
    # In this user's uploaded GSET set, duplicate "(1)" PDFs are paired copies;
    # classify as a key candidate only when a same-stem unnumbered sibling exists.
    if paired_key and re.search(r"\(\s*1\s*\)$",n):
        return "key"
    if any(x in t[:10000] for x in ["question paper","paper-ii","paper ii"]):
        return "question"
    if re.search(r"^(?:jan|ja|feb|mar|apr|may|jun|jul|jy|aug|sep|sept|oct|nov|dec)",base):
        return "question"
    return "unknown"

@app.post("/api/bulk-upload")
async def bulk_upload(subject_code: str=Form(...), subject_name: str=Form(...),
                      files: list[UploadFile]=File(...)):
    if not files:
        raise HTTPException(400, "Select at least one PDF")
    prepared=[]
    for file in files:
        if not file.filename.lower().endswith(".pdf"):
            continue
        stored=f"{uuid.uuid4().hex}_{Path(file.filename).name}"
        dest=UPLOADS/stored
        with dest.open("wb") as out:
            shutil.copyfileobj(file.file,out)
        try:
            pages=pdf_text(dest)
            full_text="\n".join(t for _,t in pages)
        except Exception:
            dest.unlink(missing_ok=True)
            continue
        kind=classify_pdf(file.filename,full_text)
        session=detect_session(full_text,file.filename)
        paper_type=detect_paper_type(full_text,file.filename)
        prepared.append({"original":file.filename,"stored":stored,"kind":kind,"session":session,
                         "paper_type":paper_type,"text":full_text})
    if not prepared:
        raise HTTPException(400,"No readable PDF files were uploaded")
    groups=sorted({(x["session"],x["paper_type"]) for x in prepared
                   if x["kind"]=="question" and x["session"]!="Session not identified"
                   and x["paper_type"] in ("Paper-I","Paper-II","Paper-III")})
    if not groups:
        groups=[("Session not identified","Paper not identified")]
    created=[]
    with conn() as c:
        paper_by_group={}
        for session,paper_type in groups:
            pid=str(uuid.uuid4())
            c.execute("""INSERT INTO papers(id,subject_code,subject_name,exam_session,paper_type,created_at,status)
                         VALUES(?,?,?,?,?,?,?)""",
                      (pid,subject_code,subject_name,session,paper_type,datetime.utcnow().isoformat(),
                       "Bulk uploaded — verify paper number before extraction"))
            paper_by_group[(session,paper_type)]=pid
            created.append({"id":pid,"exam_session":session,"paper_type":paper_type})
        holding=None
        for item in prepared:
            if item["kind"]=="syllabus":
                targets=list(paper_by_group.values()) or []
            else:
                key=(item["session"],item["paper_type"])
                target=paper_by_group.get(key)
                if target is None:
                    if holding is None:
                        holding=str(uuid.uuid4())
                        c.execute("""INSERT INTO papers(id,subject_code,subject_name,exam_session,paper_type,created_at,status)
                                     VALUES(?,?,?,?,?,?,?)""",
                                  (holding,subject_code,subject_name,"Needs review","Unassigned",
                                   datetime.utcnow().isoformat(),"Needs document/paper-number review"))
                        created.append({"id":holding,"exam_session":"Needs review","paper_type":"Unassigned"})
                    targets=[holding]
                else:
                    targets=[target]
            for pid in targets:
                session_for_doc=item["session"]
                c.execute("""INSERT INTO documents(id,paper_id,kind,original_name,stored_name,exam_session,uploaded_at)
                             VALUES(?,?,?,?,?,?,?)""",
                          (str(uuid.uuid4()),pid,item["kind"],item["original"],item["stored"],
                           session_for_doc,datetime.utcnow().isoformat()))
                if item["kind"] in ("question","key","syllabus"):
                    col={"question":"question_pdf","key":"key_pdf","syllabus":"syllabus_pdf"}[item["kind"]]
                    current=c.execute(f"SELECT {col} FROM papers WHERE id=?",(pid,)).fetchone()[0]
                    if not current:
                        c.execute(f"UPDATE papers SET {col}=? WHERE id=?",(item["stored"],pid))
    return {"subject_code":subject_code,"subject_name":subject_name,
            "files_received":len(files),"pdfs_saved":len(prepared),
            "workspaces_created":created,
            "documents":[{"filename":x["original"],"kind":x["kind"],"session":x["session"],
                          "paper_type":x["paper_type"]} for x in prepared],
            "note":"Paper-II and Paper-III are separate workspaces. Confirm every question/key pairing before extraction."}


@app.post("/api/bulk/reclassify")
def reclassify_existing(subject_code: str=Form("04"), subject_name: str=Form("Life Science")):
    # Re-read already uploaded PDFs; no browser re-upload required.
    with conn() as c:
        rows=c.execute("""SELECT d.*, p.subject_code FROM documents d
                          JOIN papers p ON p.id=d.paper_id
                          WHERE p.subject_code=?""",(subject_code,)).fetchall()
        if not rows:
            raise HTTPException(404,"No previously uploaded PDFs found for this subject on this computer")
        unique={}
        for row in rows:
            unique.setdefault(row["stored_name"],dict(row))
        results=[]
        for d in unique.values():
            path=UPLOADS/d["stored_name"]
            if not path.exists():
                continue
            full="\n".join(t for _,t in pdf_text(path))
            original_stem=Path(d["original_name"]).stem.lower()
            base=re.sub(r"\s*\(\d+\)$","",original_stem).strip()
            is_numbered=bool(re.search(r"\(\s*1\s*\)$",original_stem))
            sibling=any(Path(x["original_name"]).stem.lower()==base for x in unique.values())
            paired=is_numbered and sibling
            kind=classify_pdf(d["original_name"],full,paired_key=paired)
            session=detect_session(full,d["original_name"])
            paper_type=detect_paper_type(full,d["original_name"])
            results.append({"stored_name":d["stored_name"],"name":d["original_name"],"kind":kind,
                            "session":session,"paper_type":paper_type,"paired_key_candidate":paired})
        # Group by both session and paper number; do not collapse Paper-II and Paper-III.
        question_groups=sorted({(x["session"],x["paper_type"]) for x in results
                                if x["kind"]=="question" and x["session"]!="Session not identified"})
        if not question_groups:
            question_groups=[("Session not identified","Paper not identified")]
        paper_by_group={}
        for session,paper_type in question_groups:
            existing=c.execute("""SELECT id FROM papers WHERE subject_code=? AND exam_session=? AND paper_type=?
                                  ORDER BY created_at LIMIT 1""",(subject_code,session,paper_type)).fetchone()
            if existing:
                pid=existing["id"]
                c.execute("UPDATE papers SET subject_name=?,status='Reclassified — verify documents before extraction' WHERE id=?",
                          (subject_name,pid))
            else:
                pid=str(uuid.uuid4())
                c.execute("""INSERT INTO papers(id,subject_code,subject_name,exam_session,paper_type,created_at,status)
                             VALUES(?,?,?,?,?,?,?)""",
                          (pid,subject_code,subject_name,session,paper_type,datetime.utcnow().isoformat(),
                           "Reclassified — verify documents before extraction"))
            paper_by_group[(session,paper_type)]=pid
        unresolved=[x for x in results if x["kind"]=="unknown" or x["session"]=="Session not identified"]
        holding_pid=None
        if unresolved:
            existing=c.execute("""SELECT id FROM papers WHERE subject_code=? AND exam_session='Needs review'
                                  ORDER BY created_at LIMIT 1""",(subject_code,)).fetchone()
            if existing:
                holding_pid=existing["id"]
                c.execute("UPDATE papers SET subject_name=?,status='Needs manual document review' WHERE id=?",
                          (subject_name,holding_pid))
            else:
                holding_pid=str(uuid.uuid4())
                c.execute("""INSERT INTO papers(id,subject_code,subject_name,exam_session,paper_type,created_at,status)
                             VALUES(?,?,?,?,?,?,?)""",
                          (holding_pid,subject_code,subject_name,"Needs review","Unassigned",datetime.utcnow().isoformat(),
                           "Needs manual document review"))
        # Assign each physical file once. Answer-key pairing remains a candidate requiring confirmation.
        for item in results:
            if item["kind"]=="syllabus":
                target=next(iter(paper_by_group.values()))
            elif item["kind"]=="unknown" or item["session"]=="Session not identified":
                target=holding_pid
            else:
                target=paper_by_group.get((item["session"],item["paper_type"]),holding_pid)
            row=c.execute("SELECT id FROM documents WHERE stored_name=? ORDER BY uploaded_at LIMIT 1",
                          (item["stored_name"],)).fetchone()
            if row and target:
                c.execute("UPDATE documents SET kind=?,exam_session=?,paper_id=? WHERE id=?",
                          (item["kind"],item["session"],target,row["id"]))
        # Share syllabus reference across all identified year/paper workspaces.
        syllabus=[x for x in results if x["kind"]=="syllabus"]
        if syllabus:
            sy=syllabus[0]
            for (session,paper_type),pid in paper_by_group.items():
                exists=c.execute("SELECT id FROM documents WHERE paper_id=? AND kind='syllabus' AND stored_name=?",
                                 (pid,sy["stored_name"])).fetchone()
                if not exists:
                    c.execute("""INSERT INTO documents(id,paper_id,kind,original_name,stored_name,exam_session,uploaded_at)
                                 VALUES(?,?,?,?,?,?,?)""",
                              (str(uuid.uuid4()),pid,"syllabus",sy["name"],sy["stored_name"],session,datetime.utcnow().isoformat()))
                c.execute("UPDATE papers SET syllabus_pdf=?,subject_name=? WHERE id=?",
                          (sy["stored_name"],subject_name,pid))
        # Refresh legacy columns and subject names for the UI.
        for group,pid in paper_by_group.items():
            c.execute("UPDATE papers SET subject_name=?,paper_type=? WHERE id=?",(subject_name,group[1],pid))
            for kind,col in [("question","question_pdf"),("key","key_pdf"),("syllabus","syllabus_pdf")]:
                dr=c.execute("SELECT stored_name FROM documents WHERE paper_id=? AND kind=? ORDER BY original_name LIMIT 1",
                             (pid,kind)).fetchone()
                if dr:
                    c.execute(f"UPDATE papers SET {col}=? WHERE id=?",(dr["stored_name"],pid))
        return {"subject_code":subject_code,"subject_name":subject_name,"unique_pdfs_reviewed":len(results),
                "year_workspaces":len(question_groups),"documents":results,
                "unresolved_count":len(unresolved),
                "note":"Paper number is parsed from filename p1/p2/p3 token. Key pairing is provisional; verify official key before extraction."}

@app.get("/api/papers/{pid}/documents")
def list_documents(pid: str):
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT * FROM documents WHERE paper_id=? ORDER BY kind, original_name",(pid,))]

@app.post("/api/papers/{pid}/extract-all")
def extract_all(pid: str):
    with conn() as c:
        paper=c.execute("SELECT * FROM papers WHERE id=?",(pid,)).fetchone()
        if not paper: raise HTTPException(404,"Paper not found")
        docs=[dict(x) for x in c.execute("SELECT * FROM documents WHERE paper_id=?",(pid,))]
        if not docs and paper["question_pdf"]:
            docs=[{"kind":"question","stored_name":paper["question_pdf"],"original_name":paper["question_pdf"]}]
        qdocs=[d for d in docs if d["kind"]=="question"]
        if not qdocs: raise HTTPException(400,"No question-paper PDF attached to this workspace")
        inserted=0; key_pairs=0
        for docrow in qdocs:
            path=UPLOADS/docrow["stored_name"]
            candidates=parse_candidates(path)
            for q in candidates:
                qid=str(uuid.uuid4())
                c.execute("""INSERT INTO questions(id,paper_id,qno,question,option_a,option_b,option_c,option_d,
                  source_file,source_page,confidence,review_flag,review_note)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                  (qid,pid,q["qno"],q["question"],q["option_a"],q["option_b"],q["option_c"],q["option_d"],
                   docrow["original_name"],q["source_page"],q["confidence"],1,q["review_note"]))
                inserted+=1
        keydocs=[d for d in docs if d["kind"]=="key"]
        for kd in keydocs:
            raw="\n".join(t for _,t in pdf_text(UPLOADS/kd["stored_name"]))
            pairs=re.findall(r'(?:Q\s*)?(\d{1,3})\s*(?:[-:.)]|\s{1,})\s*\(?([A-D1-4Z])\)?',raw,re.I)
            for qno,ans in pairs:
                row=c.execute("SELECT id FROM questions WHERE paper_id=? AND qno=?",(pid,qno)).fetchall()
                if len(row)==1:
                    c.execute("UPDATE questions SET official_answer=?,review_flag=1,review_note=? WHERE id=?",
                              (ans.upper(),"Imported from attached answer-key PDF; verify against official final key.",row[0]["id"]))
                    key_pairs+=1
        c.execute("UPDATE papers SET status='Bulk extraction complete — review required' WHERE id=?",(pid,))
    return {"question_pdfs":len(qdocs),"answer_key_pdfs":len(keydocs),"draft_questions_created":inserted,
            "answer_key_pairs_imported":key_pairs,
            "note":"All extracted questions and imported answers remain unverified until human source review."}

@app.post("/api/papers/{pid}/extract")
def extract(pid: str):
    with conn() as c:
        p=c.execute("SELECT * FROM papers WHERE id=?",(pid,)).fetchone()
        if not p: raise HTTPException(404,"Paper not found")
        if not p["question_pdf"]: raise HTTPException(400,"Upload question paper PDF first")
        path=UPLOADS/p["question_pdf"]
        candidates=parse_candidates(path)
        inserted=0
        for q in candidates:
            qid=str(uuid.uuid4())
            c.execute("""INSERT INTO questions(id,paper_id,qno,question,option_a,option_b,option_c,option_d,
              source_file,source_page,confidence,review_flag,review_note)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (qid,pid,q["qno"],q["question"],q["option_a"],q["option_b"],q["option_c"],q["option_d"],
               p["question_pdf"],q["source_page"],q["confidence"],1,q["review_note"]))
            inserted+=1
        c.execute("UPDATE papers SET status='Extracted — Review Required' WHERE id=?",(pid,))
    return {"candidates_created":inserted,"note":"Draft extraction only. Check every question against the PDF. Scanned pages may yield zero candidates."}

@app.get("/api/papers/{pid}/questions")
def get_questions(pid: str):
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT * FROM questions WHERE paper_id=? ORDER BY CAST(qno AS INTEGER), qno",(pid,))]

@app.patch("/api/questions/{qid}")
def update_question(qid: str, payload: dict):
    allowed={"qno","question","option_a","option_b","option_c","option_d","official_answer",
             "extracted_answer","syllabus_unit","review_flag","review_note","approved"}
    updates={k:v for k,v in payload.items() if k in allowed}
    if not updates: raise HTTPException(400,"No editable fields supplied")
    if updates.get("approved") in (1,True):
        # Approval is blocked until required content and official answer exist.
        with conn() as c:
            row=c.execute("SELECT * FROM questions WHERE id=?",(qid,)).fetchone()
            if not row: raise HTTPException(404,"Question not found")
            merged=dict(row); merged.update(updates)
            if not merged["question"] or not merged["official_answer"]:
                raise HTTPException(400,"Cannot approve: question text and official final-key answer are required")
            if merged["official_answer"] not in ("A","B","C","D","1","2","3","4"):
                raise HTTPException(400,"Official answer must be A-D or 1-4")
            updates["review_flag"]=0
            updates["review_note"]="Approved by human reviewer after source verification."
    sql=", ".join(f"{k}=?" for k in updates)
    with conn() as c:
        cur=c.execute(f"UPDATE questions SET {sql} WHERE id=?",(*updates.values(),qid))
        if not cur.rowcount: raise HTTPException(404,"Question not found")
    return {"updated":True}

@app.post("/api/papers/{pid}/syllabus-units")
def add_unit(pid: str, payload: dict):
    name=(payload.get("unit_name") or "").strip()
    if not name: raise HTTPException(400,"unit_name required")
    uid=str(uuid.uuid4())
    with conn() as c:
        c.execute("INSERT INTO syllabus_units(id,paper_id,unit_name,description) VALUES(?,?,?,?)",
                  (uid,pid,name,payload.get("description","")))
    return {"id":uid,"unit_name":name}

@app.get("/api/papers/{pid}/syllabus-units")
def units(pid: str):
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT * FROM syllabus_units WHERE paper_id=?",(pid,))]

@app.post("/api/papers/{pid}/import-key-text")
def import_key(pid: str, payload: dict):
    raw=payload.get("text","")
    # Supports lines such as 1-A, Q1: B, 1) C. Always requires reviewer confirmation.
    pairs=re.findall(r'(?:Q\s*)?(\d{1,3})\s*[-:.)]\s*\(?([A-D1-4])\)?',raw,re.I)
    changed=0
    with conn() as c:
        for qno,ans in pairs:
            row=c.execute("SELECT id FROM questions WHERE paper_id=? AND qno=?",(pid,qno)).fetchone()
            if row:
                a=ans.upper()
                c.execute("UPDATE questions SET official_answer=?,review_flag=1,review_note='Imported from key text; verify against official final key.' WHERE id=?",(a,row["id"]))
                changed+=1
    return {"pairs_detected":len(pairs),"questions_updated":changed,"note":"Imported answers remain unapproved pending official-key review."}

@app.get("/api/papers/{pid}/export")
def export_json(pid: str):
    with conn() as c:
        p=c.execute("SELECT * FROM papers WHERE id=?",(pid,)).fetchone()
        if not p: raise HTTPException(404,"Paper not found")
        rows=[dict(x) for x in c.execute("SELECT * FROM questions WHERE paper_id=? ORDER BY CAST(qno AS INTEGER)",(pid,))]
    result={"subject_code":p["subject_code"],"subject_name":p["subject_name"],"exam_session":p["exam_session"],
      "paper_type":p["paper_type"],"export_status":"DRAFT_REVIEW_REQUIRED",
      "warning":"Only approved records should be used in production. Review all source pages and final answer keys.",
      "questions":[{"question_no":r["qno"],"question":r["question"],
        "options":{"A":r["option_a"],"B":r["option_b"],"C":r["option_c"],"D":r["option_d"]},
        "answer":r["official_answer"],"syllabus_unit":r["syllabus_unit"],
        "source":{"file":r["source_file"],"page":r["source_page"]},
        "review_flag":bool(r["review_flag"]),"review_note":r["review_note"],"approved":bool(r["approved"])}
        for r in rows]}
    out=DATA/f"{pid}_draft_export.json"
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    return FileResponse(out,media_type="application/json",filename=f"gset_{p['subject_code']}_{pid[:8]}.json")

@app.get("/api/papers/{pid}/summary")
def summary(pid: str):
    with conn() as c:
        total=c.execute("SELECT COUNT(*) n FROM questions WHERE paper_id=?",(pid,)).fetchone()["n"]
        approved=c.execute("SELECT COUNT(*) n FROM questions WHERE paper_id=? AND approved=1",(pid,)).fetchone()["n"]
        flagged=c.execute("SELECT COUNT(*) n FROM questions WHERE paper_id=? AND review_flag=1",(pid,)).fetchone()["n"]
        missing=c.execute("SELECT COUNT(*) n FROM questions WHERE paper_id=? AND (official_answer IS NULL OR official_answer='')",(pid,)).fetchone()["n"]
    return {"total":total,"approved":approved,"review_flags":flagged,"missing_official_answers":missing}
