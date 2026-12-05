import pandas as pd, numpy as np, matplotlib.pyplot as plt
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
import sys
OUT=Path('wasteless_results'); OUT.mkdir(exist_ok=True)
raw=pd.read_csv(sys.argv[1] if len(sys.argv)>1 else 'campus_meals.csv')
d=raw.drop_duplicates().copy(); d['date']=pd.to_datetime(d.date); d=d.sort_values(['date','meal_type']).reset_index(drop=True)
bad=d.meals_demanded.ne(d.meals_served+d.students_turned_away)
cor=d.loc[bad,['date','meal_type','meals_demanded','meals_served','students_turned_away']].copy(); cor['corrected_demand']=cor.meals_served+cor.students_turned_away; cor.to_csv(OUT/'demand_corrections.csv',index=False)
d.loc[bad,'meals_demanded']=d.meals_served+d.students_turned_away
qty=['hostel_students_present','meals_prepared','meals_served','students_turned_away','food_wasted','meals_demanded']
checks={'negative quantities':(d[qty]<0).any(axis=1).sum(),'duplicate date meal':d.duplicated(['date','meal_type']).sum(),'invalid weekday':(d.date.dt.day_name()!=d.day_of_week).sum(),'served exceeds prepared':(d.meals_served>d.meals_prepared).sum(),'demand exceeds hostel count':(d.meals_demanded>d.hostel_students_present).sum(),'demand balance':(d.meals_demanded!=d.meals_served+d.students_turned_away).sum(),'waste balance':(d.food_wasted!=d.meals_prepared-d.meals_served).sum(),'shortage and waste':((d.students_turned_away>0)&(d.food_wasted>0)).sum(),'invalid binary flag':(~d[['exam_week','public_holiday','semester_break','special_menu']].isin([0,1])).any(axis=1).sum(),'invalid meal type':(~d.meal_type.isin(['Breakfast','Lunch','Supper'])).sum(),'incomplete dates':(d.groupby('date').size()!=3).sum(),'missing calendar dates':len(pd.date_range(d.date.min(),d.date.max()).difference(d.date)),'temperature outside broad physical range':(~d.temperature_c.between(-50,60)&d.temperature_c.notna()).sum()}
log=['Raw rows: '+str(len(raw)),'Exact duplicates removed: '+str(raw.duplicated().sum()),'Demand corrected by served + turned away: '+str(bad.sum()),'Missing weather after dedup: '+str(d.weather.isna().sum()),'Missing temperature after dedup: '+str(d.temperature_c.isna().sum())]+[f'{k}: {v}' for k,v in checks.items()]
assert not any(checks.values()),checks
# preserve missingness explicitly; fill temperature using earlier observations only, same meal type
# initial fallback is fixed domain assumption, not future data
for c in ['weather','temperature_c']: d[c+'_missing']=d[c].isna().astype(int)
d.weather=d.weather.fillna('Unknown')
d.temperature_c=d.temperature_c.fillna(d.groupby('meal_type').temperature_c.transform(lambda s:s.shift().expanding().median())).fillna(28.0)
d.to_csv(OUT/'processed_data.csv',index=False)
log+=['Clean rows: '+str(len(d)), 'Remaining missing cells: '+str(d.isna().sum().sum()),'Weather missing -> Unknown; temperature -> prior same-meal expanding median (28 C fallback).','Units interpreted as meal counts, not kilograms. Synthetic provenance unverified; no real-world accuracy claim.']
(OUT/'cleaning_log.txt').write_text('\n'.join(log))
# historical comparable meal: previous four same weekday and meal observations
keys=['day_of_week','meal_type']; d['historical_avg_4']=d.groupby(keys).meals_demanded.transform(lambda s:s.shift(1).rolling(4,min_periods=1).mean()); d['history_count']=d.groupby(keys).cumcount().clip(upper=4)
d['historical_avg_same_meal']=d.groupby('meal_type').meals_demanded.transform(lambda s:s.shift().rolling(7,min_periods=1).mean()); d['month']=d.date.dt.month
# previous-day same-meal hostel count available even when current headcount unknown
# current hostel count is excluded from primary model unless availability is verified
d['previous_meal_hostel_count']=d.groupby('meal_type').hostel_students_present.shift()
d.to_csv(OUT/'historical_features.csv',index=False)
plt.rcParams.update({'figure.figsize':(10,5),'figure.dpi':120,'axes.grid':True,'grid.alpha':.2})
def save(name,x='',y=''):
 plt.xlabel(x);plt.ylabel(y);plt.tight_layout();plt.savefig(OUT/(name+'.png'));plt.close()
daily=d.groupby('date').agg(hostel=('hostel_students_present','mean'),demand=('meals_demanded','sum'),prepared=('meals_prepared','sum'),served=('meals_served','sum'),waste=('food_wasted','sum'),shortage=('students_turned_away','sum'))
plt.plot(daily.hostel,alpha=.35,label='Daily mean');plt.plot(daily.hostel.rolling(7).mean(),label='7-day average');plt.legend();plt.title('Hostel attendance trend');save('01_attendance','Date','Students present')
for c in ['demand','prepared','served']: plt.plot(daily[c].rolling(7).mean(),label=c)
plt.legend();plt.title('Daily meal totals: 7-day rolling average');save('02_meal_trends','Date','Meals')
plt.plot(daily.waste,alpha=.35,label='Daily waste');plt.plot(daily.waste.rolling(7).mean(),label='7-day average');plt.legend();plt.title('Food waste trend');save('03_waste_trend','Date','Meal equivalents')
for meal,g in d.groupby('meal_type'): plt.scatter(g.hostel_students_present,g.meals_demanded,s=8,alpha=.35,label=meal)
plt.legend();plt.title('Attendance versus demand by meal');save('04_attendance_demand','Hostel students present','Meals demanded')
order=['Breakfast','Lunch','Supper']; d.groupby('meal_type')[['meals_prepared','meals_served','meals_demanded','food_wasted']].mean().reindex(order).plot.bar(rot=0);plt.title('Average meal quantities by category');save('05_meal_comparison','Meal type','Meals')
w=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']; d.groupby('day_of_week').food_wasted.mean().reindex(w).plot.bar(rot=30);plt.title('Average waste by weekday');save('06_weekday_waste','Weekday','Wasted meals')
plt.hist(raw.meals_demanded,bins=50,alpha=.6,label='Raw');plt.hist(d.meals_demanded,bins=50,alpha=.6,label='Clean');plt.legend();plt.title('Demand distribution before and after correction');save('07_demand_distribution','Meals demanded','Frequency')
plt.plot(daily.shortage,alpha=.5);plt.title('Daily unmet demand');save('08_shortage','Date','Students turned away')
# split entire dates 70/15/15; evaluate walk-forward one meal at a time with past outcomes available
unique=d.date.drop_duplicates().to_numpy(); a=int(.7*len(unique));b=int(.85*len(unique)); train=d.date<unique[a]; val=(d.date>=unique[a])&(d.date<unique[b]); test=d.date>=unique[b]
cat=['day_of_week','meal_type']; num=['exam_week','public_holiday','semester_break','special_menu','month','historical_avg_4','historical_avg_same_meal','previous_meal_hostel_count']; features=cat+num
# weather and current hostel headcount excluded because timing unknown
prep=ColumnTransformer([('cat',OneHotEncoder(handle_unknown='ignore'),cat),('num',make_pipeline(SimpleImputer(strategy='median'),StandardScaler()),num)])
models={'Linear regression':LinearRegression(),'Random forest':RandomForestRegressor(n_estimators=150,min_samples_leaf=4,random_state=42,n_jobs=2)}
y=d.meals_demanded; pred={}; metrics=[]
def score(name,split,mask,p):
 t=y[mask];metrics.append(dict(model=name,split=split,MAE=mean_absolute_error(t,p),RMSE=mean_squared_error(t,p)**.5,R2=r2_score(t,p)))
base=d.historical_avg_4.fillna(d.historical_avg_same_meal).fillna(y[train].median())
for split,mask in [('validation',val),('test',test)]: score('Historical average',split,mask,base[mask])
pred['Historical average']=base[test].to_numpy()
for name,model in models.items():
 pipe=make_pipeline(prep,model);pipe.fit(d.loc[train,features],y[train]);score(name,'validation',val,np.maximum(0,pipe.predict(d.loc[val,features])));p=np.maximum(0,pipe.predict(d.loc[test,features]));score(name,'test',test,p);pred[name]=p
m=pd.DataFrame(metrics);m.to_csv(OUT/'model_metrics.csv',index=False);best=m[m.split=='validation'].sort_values('MAE').iloc[0].model
res=d.loc[test,['date','meal_type','meals_demanded']].copy()
for name,p in pred.items():res[name]=p
res['residual']=res.meals_demanded-res[best];res.to_csv(OUT/'test_predictions.csv',index=False)
actual=res.meals_demanded; p=res[best]; limit=max(actual.max(),p.max())*1.03
plt.scatter(actual,p,s=14,alpha=.5);plt.plot([0,limit],[0,limit],'--',label='Ideal y=x');plt.legend();plt.title('Actual versus predicted: '+best);save('09_actual_predicted','Actual demand (meals)','Predicted demand (meals)')
plt.scatter(p,actual-p,s=14,alpha=.5);plt.axhline(0,linestyle='--');plt.title('Residuals: '+best);save('10_residuals','Predicted meals','Actual minus predicted (meals)')
q=res.groupby('date')[['meals_demanded',best]].sum();q.plot();plt.title('Test period: daily actual and predicted demand');save('11_test_trend','Date','Meals per day')
plt.hist(actual-p,bins=30);plt.axvline(0,linestyle='--');plt.title('Test prediction error distribution');save('12_residual_distribution','Residual (meals)','Frequency')
plt.plot([0,limit],[0,limit]);plt.title('Ideal reference: perfect predictions (not observed results)');save('13_ideal_prediction','Actual meals','Predicted meals')
rng=np.random.default_rng(42);x=np.linspace(0,limit,250);plt.scatter(x,rng.normal(0,limit*.018,len(x)),s=12,alpha=.6);plt.axhline(0,linestyle='--');plt.title('Ideal reference: small unbiased random residuals (illustrative)');save('14_ideal_residuals','Predicted meals','Residual (meals)')
for i,(mask,name) in enumerate([(train,'Train'),(val,'Validation'),(test,'Test')]): print(name,mask.sum(),d.loc[mask,'date'].min(),d.loc[mask,'date'].max())
print('\n'.join(log));print(m.to_string(index=False));print('Selected:',best);print(cor.to_string(index=False));print('waste',d.food_wasted.sum(),'prepared',d.meals_prepared.sum(),'shortage',d.students_turned_away.sum());print(d.groupby('meal_type')[['meals_demanded','food_wasted']].mean())
