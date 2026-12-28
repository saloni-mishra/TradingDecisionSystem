# Factor Ablation Analysis

## Objective
To understand how each factor contributes to the five-factor trading decision system, one factor was removed at a time while keeping the remaining strategy rules unchanged.

## Baseline
- Trades: 22
- Return: +1.22%
- Maximum drawdown: -6.24%

## Results

| Removed factor | Trades | Return | Maximum drawdown |
|---|---:|---:|---:|
| Trend | 12 | +1.74% | -2.79% |
| Momentum | 14 | -1.57% | -5.82% |
| Volume | 11 | +1.57% | -5.32% |
| Volatility | 21 | +5.93% | -8.07% |
| Gap absorption | 21 | +0.48% | -6.97% |

## Observations
- Momentum and gap absorption appear to contribute positively to baseline performance.
- Removing trend and volume improved the training-period results.
- Removing volatility increased returns but also increased maximum drawdown.
- The results show that factor contributions are not equal.

## Limitations
- Each experiment uses the training period only.
- Removing a factor changes the combined score and may change trade frequency.
- Volatility also affects position sizing.
- This experiment does not establish that a factor will behave similarly in future market conditions.

## Conclusion
The ablation test highlights the individual and interacting effects of the five factors. All five remain in the official model to preserve the original design. Further validation would be required before changing the factor set. With 11 to 22 trades, these differences may be chance.