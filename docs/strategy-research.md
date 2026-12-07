
# QuantSight AI: Strategy Research

**Prepared by:** Chelsea Mejica  
**Course:** FIN1209 – Technical Analysis  
**Role:** Strategy Research

## 1. Project Prediction

QuantSight AI is a machine learning-based forecasting dashboard that predicts whether the next U.S. trading session will close higher or not. It analyzes historical market data and technical indicators, including RSI, MACD, moving averages, returns, volume, and volatility. The dashboard covers Apple (AAPL), Microsoft (MSFT), NVIDIA (NVDA), Amazon (AMZN), and Tesla (TSLA), using SPY as its shared market benchmark.

The prediction target has two classifications: Up, when the next session's split-adjusted closing price is higher, and Not Up, when the closing price is equal to or lower.

## 2. Logistic Regression

Logistic Regression is a classification algorithm that estimates the probability of an outcome belonging to a particular category. In QuantSight AI, it uses learned relationships between historical market indicators and outcomes to estimate the probability of the next trading session closing higher (Up) or not (Not Up).

## 3. Random Forest

Random Forest is an ensemble learning algorithm that combines multiple decision trees to produce a classification. Each tree evaluates patterns in the available data, and their probability estimates are combined to determine the final prediction. This approach allows the model to capture more complex relationships within the data.

QuantSight AI uses both models to compare different machine learning approaches and evaluate their predictive performance across different evaluation periods.

## 4. Accuracy vs. Profitability

Accuracy measures how often a model makes correct predictions, while profitability measures whether a trading strategy generates positive financial returns.

High prediction accuracy does not guarantee profit because successful trades and unsuccessful trades may have different financial outcomes. For example, a model that correctly predicts three out of five trades has 60% accuracy. However, if each successful trade earns $1 and each unsuccessful trade loses $5, the total result would be a $7 loss before transaction costs.

Trading fees and other transaction costs can further reduce returns. Therefore, evaluating a trading strategy requires more than prediction accuracy; it also requires backtesting that considers trading outcomes and implementation costs.

In QuantSight AI's five-stock exploratory benchmark, Optimized Logistic Regression achieved 51.20% directional accuracy, while Fixed Random Forest achieved 50.96%. In the five-stock exploratory demo, Logistic Regression achieved 40.95%, while Random Forest achieved 47.62%. These results show that model performance can vary across evaluation periods. However, these figures represent historical evaluation results and do not establish how the models will perform on fresh, independent market data. Fresh independent performance has not yet been measured. Furthermore, since verified net trading returns after transaction costs are not provided, the profitability of either model cannot be established from directional accuracy alone.
## 5. References

1. Scikit-learn Developers. (n.d.). [LogisticRegression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html).

2. Scikit-learn Developers. (n.d.). [RandomForestClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html).

3. Lewis-Cheetham, J., Li, Y., Liberatore, F., & Wang, Q. (2024). *The Impact of Transaction Costs on Forecast-Based Trading Strategy Performance*. Cardiff University. https://orca.cardiff.ac.uk/id/eprint/172410/

4. QuantSight AI. (2026). *Project README: Methodology and Results*. FIN1209 Group 3 GitHub Repository.
