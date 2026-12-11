import pickle, joblib, sys, json, numpy as np, sklearn, xgboost
R="C:/Users/Dell/Downloads/Medical project/"
print("sklearn",sklearn.__version__,"xgb",xgboost.__version__)
for p in ["Biological_age/model.pkl","Biological_age/scaler.pkl","Biological_Age_Prediction/xgb_model_reg.pkl"]:
    try: m=joblib.load(R+p)
    except Exception as e:
        m=pickle.load(open(R+p,'rb'))
    print("==",p,type(m))
    for a in ["n_features_in_","feature_names_in_","mean_","scale_","var_","n_samples_seen_","data_min_","data_max_"]:
        if hasattr(m,a): print(a,getattr(m,a))
    if hasattr(m,"get_params"): print(m.get_params())
    if hasattr(m,"get_booster"):
        b=m.get_booster(); print("booster feats",b.feature_names,"ntrees",b.num_boosted_rounds())
        imp=b.get_score(importance_type="gain"); print("gain",imp)
    if hasattr(m,"feature_importances_"): print("imp",m.feature_importances_)
    for a in ["coef_","intercept_","n_estimators","estimators_"]:
        if hasattr(m,a) and a!="estimators_": print(a,getattr(m,a))
    print(getattr(m,"__getstate__",lambda:{})().get("_sklearn_version") if isinstance(getattr(m,"__getstate__",lambda:{})(),dict) else "")
