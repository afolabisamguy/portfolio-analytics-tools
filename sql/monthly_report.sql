-- monthly_report.sql
-- Fund-style monthly performance report: beginning/ending NAV, monthly return,
-- YTD return, annualized volatility, average Sharpe, and max drawdown per month.
-- Run against a populated portfolio_metrics table.

WITH month_bounds AS (
    SELECT
        date_trunc('month', date)::date AS month,
        MIN(date) AS month_start,
        MAX(date) AS month_end
    FROM portfolio_metrics
    GROUP BY 1
),
nav_points AS (
    SELECT
        mb.month,
        first_val.portfolio_value AS beginning_nav,
        last_val.portfolio_value  AS ending_nav
    FROM month_bounds mb
    JOIN portfolio_metrics first_val ON first_val.date = mb.month_start
    JOIN portfolio_metrics last_val  ON last_val.date  = mb.month_end
),
monthly_stats AS (
    SELECT
        date_trunc('month', date)::date AS month,
        STDDEV(daily_return) * SQRT(252)   AS volatility_annualized,
        AVG(sharpe_30d)                    AS avg_sharpe_30d,
        MIN(drawdown)                      AS max_drawdown
    FROM portfolio_metrics
    GROUP BY 1
),
ytd AS (
    SELECT
        date_trunc('month', date)::date AS month,
        (MAX(portfolio_value) / FIRST_VALUE(portfolio_value) OVER (
            PARTITION BY date_trunc('year', date) ORDER BY date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) - 1) AS ytd_return
    FROM portfolio_metrics
)
SELECT
    np.month,
    ROUND(np.beginning_nav, 2)                         AS beginning_nav,
    ROUND(np.ending_nav, 2)                            AS ending_nav,
    ROUND((np.ending_nav / np.beginning_nav - 1) * 100, 3)  AS monthly_return_pct,
    ROUND(MAX(y.ytd_return) * 100, 3)                  AS ytd_return_pct,
    ROUND(ms.volatility_annualized * 100, 3)           AS volatility_annualized_pct,
    ROUND(ms.avg_sharpe_30d, 3)                        AS avg_sharpe_ratio,
    ROUND(ms.max_drawdown * 100, 3)                    AS max_drawdown_pct
FROM nav_points np
JOIN monthly_stats ms ON ms.month = np.month
JOIN ytd y ON y.month = np.month
GROUP BY np.month, np.beginning_nav, np.ending_nav, ms.volatility_annualized, ms.avg_sharpe_30d, ms.max_drawdown
ORDER BY np.month;
