"""Learn joint bark and ground reflectance interactions with Elastic Net."""
from enum import StrEnum
import numpy as np
from sklearn.linear_model import ElasticNet
from sklearn.preprocessing import PolynomialFeatures,StandardScaler
from domain.calibration import FEATURES


class Grade(StrEnum):
    THIN="thin"
    MIDDLE="middle"
    WIDE="wide"


def grade(value):
    return Grade.THIN if value<17 else Grade.WIDE if value>=26 else Grade.MIDDLE


def train(rows,features=FEATURES):
    x=[[row[key] for key in features] for row in rows]
    y=np.array([row["diameter_cm"] for row in rows])
    interactions=PolynomialFeatures(2,interaction_only=True,include_bias=False).fit(x)
    matrix=interactions.transform(x)
    scaler=StandardScaler().fit(matrix)
    train_matrix=scaler.transform(matrix)
    model=ElasticNet(alpha=.045,l1_ratio=.45,max_iter=4000,random_state=6711).fit(train_matrix,y)
    detail={"features":list(features),
            "terms":interactions.get_feature_names_out(features).tolist(),
            "coefficients":model.coef_.tolist(),"intercept":float(model.intercept_),
            "training_rmse":float(np.sqrt(np.mean((model.predict(train_matrix)-y)**2))),
            "training_count":len(rows)}
    return {"interactions":interactions,"scaler":scaler,"model":model,"detail":detail}


def predict(fitted,proposal,features=FEATURES):
    vector=fitted["scaler"].transform(
        fitted["interactions"].transform([[proposal[key] for key in features]]))
    return max(.1,float(fitted["model"].predict(vector)[0]))


def estimate(proposal,rows,features=FEATURES):
    fitted=train(rows,features)
    value=predict(fitted,proposal,features)
    return value,grade(value),fitted["detail"]
