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


def estimate(proposal,rows):
    x=[[row[key] for key in FEATURES] for row in rows]
    y=np.array([row["diameter_cm"] for row in rows])
    interactions=PolynomialFeatures(2,interaction_only=True,include_bias=False).fit(x)
    matrix=interactions.transform(x)
    scaler=StandardScaler().fit(matrix)
    train=scaler.transform(matrix)
    model=ElasticNet(alpha=.045,l1_ratio=.45,max_iter=4000,random_state=6711).fit(train,y)
    vector=scaler.transform(interactions.transform([[proposal[key] for key in FEATURES]]))
    fitted=max(.1,float(model.predict(vector)[0]))
    detail={"terms":interactions.get_feature_names_out(FEATURES).tolist(),
            "coefficients":model.coef_.tolist(),"training_rmse":float(np.sqrt(np.mean((model.predict(train)-y)**2))),
            "training_count":len(rows)}
    return fitted,grade(fitted),detail
