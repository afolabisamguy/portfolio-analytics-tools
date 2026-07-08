-- drawdown_analysis.sql
-- Identifies distinct drawdown episodes (peak -> trough -> recovery) rather than
-- just the daily drawdown number. Useful for risk reporting and investor letters.

WITH running_peak AS (
    SELECT
        date,
        portfolio_value,
        drawdown,
        MAX(portfolio_value) OVER (ORDER BY date) AS peak_value,
        CASE WHEN drawdown < 0 THEN 1 ELSE 0 END AS in_drawdown
    FROM portfolio_metrics
),
episodes AS (
    SELECT
        *,
        SUM(CASE WHEN in_drawdown = 0 THEN 1 ELSE 0 END) OVER (ORDER BY date) AS episode_group
    FROM running_peak
),
drawdown_episodes AS (
    SELECT
        episode_group,
        MIN(date) AS start_date,
        MAX(date) FILTER (WHERE drawdown = MIN(drawdown) OVER (PARTITION BY episode_group)) AS trough_date,
        MAX(date) AS end_date,
        MIN(drawdown) AS max_drawdown,
        MAX(peak_value) AS peak_value
    FROM episodes
    WHERE in_drawdown = 1
    GROUP BY episode_group
)
SELECT
    start_date,
    trough_date,
    end_date AS recovery_or_latest_date,
    ROUND(peak_value, 2)        AS peak_value,
    ROUND(max_drawdown * 100, 3) AS max_drawdown_pct,
    (end_date - start_date)      AS days_duration
FROM drawdown_episodes
WHERE max_drawdown <= -0.02  -- filter to episodes deeper than 2%, adjust as needed
ORDER BY max_drawdown ASC;
