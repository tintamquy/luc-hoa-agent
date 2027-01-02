"""Thử đĩa đầy: chặn cỡ tệp ở nhiều mức rồi xem sổ trả lời và mở lại ra sao. Chỉ chạy trên Linux, không cần root. Chỉ dùng sổ giả.

    python3 -X utf8 thu_dia_day.py TEP_GHI_SO TEP_CHAY_THU

Người soát chéo viết cho bản 11, sửa lại cho bản 12.
"""
import sys,json,subprocess,pathlib,tempfile,resource,signal,shutil,os,collections
L=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(L))
import thu_so
from thu_cong_ty import LAP
B,C=(pathlib.Path(x).resolve() for x in sys.argv[1:3])
D=L.parent/"mau/khoi-dau.json";DAU=json.loads(D.read_text("utf-8"));LUC="2027-01-01 09:00:00";M="ab"*16
T=pathlib.Path(tempfile.mkdtemp(prefix="thu-so-day-"))
LT=pathlib.Path(tempfile.mkdtemp(prefix="thu-so-lenh-"))
def chay(t,ds,lim=None,ct=False):
    l=LT/"l";l.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in ds),"utf-8")
    def pre():
        if lim is not None: signal.signal(signal.SIGXFSZ,signal.SIG_IGN);resource.setrlimit(resource.RLIMIT_FSIZE,(lim,lim))
    a=[str(C),str(t),str(D),"77",str(l)] if ct else [str(B),str(t),str(D),LUC,M,str(l)]
    q=subprocess.run(a,capture_output=True,text=True,preexec_fn=pre,restore_signals=False);return q.returncode,(q.stdout+q.stderr).rstrip("\n").split("\n")
kq=collections.Counter();loi=[]
def xet(n,d,s=""):
    kq[n,bool(d)]+=1
    if not d: loi.append((n,s))
if __name__=="__main__":
    them=[["them",LUC,"giao","chuyện số %d"%i,M] for i in range(5)]
    g=T/"g.jsonl";chay(g,[]);n0=g.stat().st_size;g.unlink();chay(g,them);full=g.read_bytes();moc=[i+1 for i,c in enumerate(full) if c==10]
    print("khoi dau",n0,"du",len(full));mau={}
    # A: gioi han tung byte mot
    for lim in range(n0,len(full)+1,3):
        t=T/"a.jsonl"
        for f in T.glob("a.*"): f.unlink()
        m,r=chay(t,them,lim);b=t.read_bytes();roi=sum(x<=lim for x in moc)-1
        cr=[i for i,x in enumerate(r) if x.startswith("Chưa rõ")]
        mau.setdefault(tuple(x[:60] for x in r),lim)
        if lim<len(full): xet("A bao chua ro dung 1 lan",len(cr)==1,r);xet("A moi lenh sau bi tu choi",len(r)==5-roi+1 and all("lần ghi trước hỏng" in x for x in r[1:-1]),r);xet("A ghi roi thi con",b.startswith(full[:moc[roi]]),lim)
        else: xet("A du cho thi khong loi",not cr,r)
        # mo lai khi van day: khong duoc pha
        m1,r1=chay(t,[],lim);b1=t.read_bytes();xet("A mo lai khi van day khong mat khoi",b1.startswith(full[:moc[roi]]),(lim,r1));mau.setdefault(("MO LAI VAN DAY",m1,r1[0][:110]),lim)
        m2,r2=chay(t,[["them",LUC,"giao","sau",M]]);p=thu_so.python_noi(t,DAU);b2=t.read_bytes()
        xet("A bo gioi han mo lai nguyen ven",m2==0 and p["nguyen"] and b2.startswith(full[:moc[roi]]) and len(r2)==1,(lim,m2,r2,p))
    for k,v in mau.items(): print(v,k)
    # B: che, khong mo duoc tep tam
    t=T/"b.jsonl";chay(t,them);(T/"b.tam").mkdir();m,r=chay(t,[["che",2,LUC,"lỡ ghi",M],them[0]]);print("B",m,r)
    xet("B chua ro",r[0].startswith("Chưa rõ"),r);xet("B lenh sau bi tu choi","lần ghi trước hỏng" in r[1],r)
    m,r=chay(t,[]);print("B mo lai khi van hong",m,r);xet("B khong mo khi che chua xong",m==1,r)
    (T/"b.tam").rmdir();m,r=chay(t,[]);xet("B mo lai che not",m==0 and "chuyện số 1".encode() not in t.read_bytes() and thu_so.python_noi(t,DAU)["nguyen"],r)
    # C: ca cong ty, quet tung byte
    ds=[LAP,["ngay","2027-01-01"],["tran","opus",2],["giao","việc nhỏ số một"],["chia",0,5,"Tên việc"],["luot","2027-01-01","opus"],["giao","chuyện riêng tư"],["lam",0,"giam-doc",{"lenh":"bo"},"thôi bỏ"]]
    t=T/"c.jsonl";ke=[json.loads(chay(t,[],ct=True)[1][-1])]
    for x in ds: ke.append(json.loads(chay(t,[x],ct=True)[1][-1]))
    chu=lambda k:[[v[:9]+v[10::2] for v in k[0]],*k[1:]];t.unlink();chay(t,ds,ct=True);n=t.stat().st_size
    for lim in range(n0,n,7):
        for f in T.glob("c.*"): f.unlink()
        m,r=chay(t,ds,lim,True);so=r[:-1].count("1");xet("C tra loi 1 roi 0",m==0 and r[:-1]==["1"]*so+["0"]*(len(ds)-so),r);xet("C bang trong bo nho",chu(json.loads(r[-1]))==chu(ke[so]),lim)
        m,r=chay(t,[],ct=True);xet("C mo lai dung so lenh",m==0 and chu(json.loads(r[-1])) in (chu(ke[so]),chu(ke[min(so+1,len(ds))])) and thu_so.python_noi(t,DAU)["nguyen"],(lim,r))
    print(*[(k[0],"DAT" if k[1] else "HONG",v) for k,v in kq.items()],sep="\n");print(*loi[:6],sep="\n");shutil.rmtree(LT)
    shutil.rmtree(T);sys.exit(bool(loi))
