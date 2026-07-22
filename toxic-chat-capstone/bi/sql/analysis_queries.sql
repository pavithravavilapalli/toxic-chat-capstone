-- SQL Analysis Queries — Toxic Chat Moderation
-- These queries run against the SQLite database (data/toxic_chat.db)
-- to answer the four key business questions.

-- ============================================================================
-- Question 1: What fraction of messages are toxic, and how does that trend over time?
-- ============================================================================
SELECT 
    date(created_at) AS message_date,
    COUNT(id) AS total_messages,
    SUM(CASE WHEN is_toxic = 1 THEN 1 ELSE 0 END) AS toxic_messages,
    ROUND(CAST(SUM(CASE WHEN is_toxic = 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(id) * 100, 2) AS toxicity_rate_pct
FROM messages
GROUP BY message_date
ORDER BY message_date;


-- ============================================================================
-- Question 2: Which toxicity categories are most common?
-- ============================================================================
SELECT 
    COALESCE(toxicity_category, 'none') AS category,
    COUNT(id) AS message_count,
    ROUND(CAST(COUNT(id) AS REAL) / (SELECT COUNT(*) FROM messages) * 100, 2) AS pct_of_total_messages
FROM messages
GROUP BY category
ORDER BY message_count DESC;


-- ============================================================================
-- Question 3: Does warning count correlate with a user's future toxicity rate?
-- ============================================================================
WITH user_buckets AS (
    SELECT 
        id,
        warning_count,
        CASE 
            WHEN warning_count = 0 THEN '0'
            WHEN warning_count = 1 THEN '1'
            WHEN warning_count = 2 THEN '2'
            ELSE '3+'
        END AS warning_bucket
    FROM users
)
SELECT 
    ub.warning_bucket,
    COUNT(m.id) AS total_messages,
    SUM(CASE WHEN m.is_toxic = 1 THEN 1 ELSE 0 END) AS toxic_messages,
    ROUND(CAST(SUM(CASE WHEN m.is_toxic = 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(m.id) * 100, 2) AS toxicity_rate_pct
FROM messages m
JOIN user_buckets ub ON m.user_id = ub.id
GROUP BY ub.warning_bucket
ORDER BY ub.warning_bucket;


-- ============================================================================
-- Question 4: Is there a time-of-day / day-of-week pattern to toxic message volume?
-- ============================================================================
SELECT 
    CASE strftime('%w', created_at)
        WHEN '0' THEN 'Sunday'
        WHEN '1' THEN 'Monday'
        WHEN '2' THEN 'Tuesday'
        WHEN '3' THEN 'Wednesday'
        WHEN '4' THEN 'Thursday'
        WHEN '5' THEN 'Friday'
        WHEN '6' THEN 'Saturday'
    END AS day_of_week,
    CAST(strftime('%H', created_at) AS INTEGER) AS hour_of_day,
    COUNT(id) AS total_messages,
    SUM(CASE WHEN is_toxic = 1 THEN 1 ELSE 0 END) AS toxic_messages,
    ROUND(CAST(SUM(CASE WHEN is_toxic = 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(id) * 100, 2) AS toxicity_rate_pct
FROM messages
GROUP BY strftime('%w', created_at), hour_of_day
ORDER BY strftime('%w', created_at), hour_of_day;
