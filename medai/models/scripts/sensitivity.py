import warnings; warnings.filterwarnings("ignore")
import pickle, joblib, numpy as np, pandas as pd, math
R="C:/Users/Dell/Downloads/Medical project/"
lin=pickle.load(open(R+"Biological_age/model.pkl","rb")); sc=pickle.load(open(R+"Biological_age/scaler.pkl","rb"))
xgb=joblib.load(R+"Biological_Age_Prediction/xgb_model_reg.pkl")
print("Linear raw-unit slopes (years per unit):")
names=list(sc.feature_names_in_)
for n,c,s in zip(names,lin.coef_,sc.scale_): print(f"  {n}: {c/s:+.4f}")
print("  intercept raw:", lin.intercept_-sum(lin.coef_*sc.mean_/sc.scale_))
def A(p): # p dict canonical: alb gL, creat umol, glu mmol, crp mg/L, lymph, mcv, rdw, alp, wbc, age
    return p
def lin_pred(p, crp_in):  # crp_in value passed into crp_mgdl
    x=np.array([[p['alb'],p['cr'],p['glu'],crp_in,p['ly'],p['mcv'],p['rdw'],p['alp'],p['wbc'],p['age']]])
    return float(lin.predict(sc.transform(x))[0])
def xgb_pred(p, lncrp):
    df=pd.DataFrame([{'age':p['age'],'albumin_gL':p['alb'],'creat_umol':p['cr'],'glucose_mmol':p['glu'],'lncrp':lncrp,'lymph':p['ly'],'mcv':p['mcv'],'rdw':p['rdw'],'alp':p['alp'],'wbc':p['wbc']}])
    return float(xgb.predict(df)[0])
base=dict(alb=44,cr=80,glu=5.0,crp=1.0,ly=30,mcv=90,rdw=13.0,alp=70,wbc=6.0,age=50) # crp in mg/L
def both(p):
    return lin_pred(p,p['crp']/10), xgb_pred(p, math.log(p['crp']/10))
print("\nBaseline healthy 50y (CRP 1 mg/L = 0.1 mg/dL):", ["%.1f"%v for v in both(base)])
print("\nAge sweep (healthy labs): age | linear | xgb")
for a in [20,30,40,50,60,70,80,90]:
    p=dict(base,age=a); l,x=both(p); print(f"  {a} | {l:.1f} | {x:.1f}")
print("\nPer-feature perturbation at age 50 (delta vs baseline): feature, low->(lin,xgb), high->(lin,xgb)")
b=both(base)
rng={'alb':(35,50),'cr':(50,150),'glu':(4.0,11.0),'crp':(0.3,30),'ly':(15,45),'mcv':(80,100),'rdw':(11.5,17),'alp':(40,150),'wbc':(3.5,12)}
for k,(lo,hi) in rng.items():
    out=[]
    for v in (lo,hi):
        l,x=both(dict(base,**{k:v})); out.append(f"{v}: lin {l-b[0]:+.1f}, xgb {x-b[1]:+.1f}")
    print(" ",k,"|"," | ".join(out))
print("\nCRP unit test (CRP true 5 mg/L):")
p=dict(base,crp=5)
print("  linear crp_mgdl=0.5 (correct mg/dL):", round(lin_pred(p,0.5),1), " crp_mgdl=5 (mg/L entered):", round(lin_pred(p,5),1), " crp=50:",round(lin_pred(p,50),1))
print("  xgb lncrp=ln(0.5)=%.2f:"%math.log(.5), round(xgb_pred(p,math.log(.5)),1), " lncrp=ln(5):", round(xgb_pred(p,math.log(5)),1), " raw 5 (no log):", round(xgb_pred(p,5),1), " lncrp=0:",round(xgb_pred(p,0),1))
print("\nExtremes:")
ex={'all-zero-ish': dict(alb=1,cr=1,glu=0.1,crp=0.01,ly=1,mcv=1,rdw=1,alp=1,wbc=0.1,age=50),
    'very sick 50y': dict(alb=28,cr=300,glu=15,crp=100,ly=8,mcv=105,rdw=20,alp=300,wbc=15,age=50),
    'unit error albumin g/dL 4.4': dict(base,alb=4.4),
    'unit error glucose mg/dL 90': dict(base,glu=90),
    'unit error creat mg/dL 0.9': dict(base,cr=0.9),
    'age 5': dict(base,age=5), 'age 120': dict(base,age=120), 'age -10 (linear accepts)': dict(base,age=-10)}
for n,p in ex.items():
    l=lin_pred(p,p['crp']/10)
    try: x=xgb_pred(p,math.log(p['crp']/10))
    except Exception as e: x=float('nan')
    print(f"  {n}: lin {l:.1f}, xgb {x:.1f}")
print("\nSynthetic patients comparison:")
pts={'A healthy 35F':dict(alb=46,cr=65,glu=4.8,crp=0.5,ly=35,mcv=88,rdw=12.5,alp=55,wbc=5.5,age=35),
     'B avg 55M':dict(base,age=55,glu=5.6,crp=2,rdw=13.5,alp=80),
     'C diabetic 62':dict(alb=40,cr=95,glu=9.5,crp=6,ly=25,mcv=92,rdw=14.5,alp=100,wbc=8,age=62),
     'D frail 78':dict(alb=34,cr=140,glu=6.5,crp=15,ly=18,mcv=96,rdw=16,alp=120,wbc=9,age=78),
     'E fit 70':dict(alb=45,cr=75,glu=5.0,crp=0.5,ly=32,mcv=90,rdw=12.8,alp=65,wbc=5.5,age=70)}
for n,p in pts.items():
    l,x=both(p); print(f"  {n}: chron {p['age']} | linear {l:.1f} | xgb {x:.1f} | diff {l-x:+.1f}")
print("\nNaN handling: xgb with lncrp=NaN ->", xgb_pred(base,float('nan')))
