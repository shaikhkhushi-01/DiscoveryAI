#!/usr/bin/env python3
"""Evaluate pretrained sentence-transformer retrieval on Mendeley weak labels.

The target labels are LLM-inferred and are NOT gold annotations. The model is
used only to embed abstracts; the nearest training paper's weak label is copied.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, re
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize
from sentence_transformers import SentenceTransformer

def tok(s): return re.findall(r"[a-z0-9]+", str(s).lower())
def f1(a,b):
    x,y=Counter(tok(a)),Counter(tok(b)); n=sum((x&y).values())
    if not n:return 0.0
    p,r=n/sum(y.values()),n/sum(x.values())
    return 2*p*r/(p+r)
def lcs(a,b):
    if len(a)<len(b):a,b=b,a
    prev=[0]*(len(b)+1)
    for x in a:
        cur=[0]
        for j,y in enumerate(b,1):cur.append(prev[j-1]+1 if x==y else max(prev[j],cur[-1]))
        prev=cur
    return prev[-1]
def rouge(a,b):
    x,y=tok(a),tok(b)
    if not x or not y:return 0.0
    z=lcs(x,y); p,r=z/len(y),z/len(x)
    return 2*p*r/(p+r) if p+r else 0.0
def bm25_scores(train_docs, query_docs):
    stop=set(ENGLISH_STOP_WORDS); docs=[[w for w in tok(s) if w not in stop] for s in train_docs]
    n=len(docs); avg=sum(map(len,docs))/n; df=Counter(); postings=defaultdict(list)
    for i,d in enumerate(docs):
        for w,tf in Counter(d).items():df[w]+=1;postings[w].append((i,tf,len(d)))
    idf={w:math.log(1+(n-v+0.5)/(v+0.5)) for w,v in df.items()}
    out=np.zeros((len(query_docs),n))
    for qi,q in enumerate(query_docs):
        for w in set(x for x in tok(q) if x not in stop):
            for i,tf,dl in postings.get(w,[]):
                out[qi,i]+=idf[w]*(tf*2.5/(tf+1.5*(0.25+0.75*dl/avg)))
    return out
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--csv",type=Path,required=True);ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--model",default="sentence-transformers/all-MiniLM-L6-v2")
    args=ap.parse_args()
    rows=list(csv.DictReader(args.csv.open(encoding="utf-8-sig",newline="")))
    need={"Paper ID","Abstract","Research Gap","Split","Generator Model","Primary Category"}
    if not rows or not need.issubset(rows[0]):raise ValueError(f"CSV missing fields: {sorted(need-set(rows[0] if rows else []))}")
    if len({r["Paper ID"] for r in rows})!=len(rows):raise ValueError("duplicate paper IDs")
    train=[r for r in rows if r["Split"].lower()=="train"]
    evals={s:[r for r in rows if r["Split"].lower()==s] for s in ("validation","test")}
    if not train or any(not v for v in evals.values()):raise ValueError("missing train/validation/test partition")
    def h(s):return hashlib.sha256(" ".join(s.lower().split()).encode()).hexdigest()
    th={h(r["Abstract"]) for r in train}
    for s,rs in evals.items():
        if {r["Paper ID"] for r in rs}&{r["Paper ID"] for r in train}:raise ValueError(f"paper ID leakage: {s}")
        if any(h(r["Abstract"]) in th for r in rs):raise ValueError(f"exact abstract leakage: {s}")
    model=SentenceTransformer(args.model)
    trtexts=[r["Abstract"] for r in train]
    tr_emb=model.encode(trtexts,batch_size=64,show_progress_bar=True,normalize_embeddings=True)
    vector=TfidfVectorizer(lowercase=True,strip_accents="unicode",stop_words="english",ngram_range=(1,2),min_df=2,max_features=100000,sublinear_tf=True)
    xtr=vector.fit_transform(trtexts)
    ncomp=min(256,xtr.shape[0]-1,xtr.shape[1]-1)
    svd=TruncatedSVD(n_components=ncomp,random_state=42,n_iter=7)
    ltr=normalize(svd.fit_transform(xtr))
    output={}
    for split,ev in evals.items():
        q=[r["Abstract"] for r in ev]
        qemb=model.encode(q,batch_size=64,show_progress_bar=True,normalize_embeddings=True)
        matrices={
          "tfidf":(cosine_similarity(vector.transform(q),xtr),"cosine"),
          "bm25":(bm25_scores(trtexts,q),"BM25"),
          "dense_lsa":(cosine_similarity(normalize(svd.transform(vector.transform(q))),ltr),"cosine"),
          "neural_embedding":(qemb@tr_emb.T,"cosine")
        }
        for method,(mat,score_type) in matrices.items():
            preds=[]
            for i,r in enumerate(ev):
                j=int(np.argmax(mat[i])); pred=train[j]["Research Gap"]; ref=r["Research Gap"]
                preds.append({"paper_id":r["Paper ID"],"generator_model":r["Generator Model"],
                  "primary_category":r["Primary Category"],"nearest_train_paper_id":train[j]["Paper ID"],
                  "retrieval_score":float(mat[i,j]),"token_f1":f1(ref,pred),"rouge_l_f1":rouge(ref,pred)})
            output[f"{split}/{method}"]={"n":len(preds),"token_f1_mean":float(np.mean([x["token_f1"] for x in preds])),
              "rouge_l_f1_mean":float(np.mean([x["rouge_l_f1"] for x in preds])),
              "zero_token_overlap":sum(x["token_f1"]==0 for x in preds),
              "retrieval_score_type":score_type,"predictions":preds}
    report={"report_type":"pretrained_neural_embedding_weak_label_comparison",
      "scientific_status":"exploratory_weak_label_only_not_gold_evaluation","source_csv":args.csv.name,
      "source_sha256":hashlib.sha256(args.csv.read_bytes()).hexdigest(),"train_n":len(train),
      "validation_n":len(evals["validation"]),"test_n":len(evals["test"]),
      "embedding_model":args.model,"embedding_model_description":"pretrained sentence-transformer; abstract embeddings; normalized vectors; cosine similarity",
      "prediction":"copy Research Gap text from nearest training abstract",
      "metrics":"Token F1 and ROUGE-L compare copied text to LLM-inferred weak labels; not correctness or expert agreement.",
      "methods":output,"limitations":["Weak labels are LLM-inferred, not expert validated or adjudicated.",
      "No full-text evidence grounding is evaluated.","Random splits do not support chronological generalization.",
      "Embedding retrieval only; no generation, reranking, or scientific novelty assessment."]}
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps({k:{m:v for m,v in z.items() if m not in ("predictions","retrieval_score_type")} for k,z in output.items()},indent=2))
if __name__=="__main__":main()
