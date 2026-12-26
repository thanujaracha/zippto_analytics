-- Night orders per assigned user in each group since launch, and the % lift.
-- Divide by ALL assigned users, including those who never ordered at night.
WITH users AS (
  SELECT experiment_group, count(*) AS users FROM assignment GROUP BY experiment_group
),
night AS (
  SELECT experiment_group, count(*) AS orders
  FROM fact_orders
  WHERE since_launch AND is_night
  GROUP BY experiment_group
),
per_user AS (
  SELECT experiment_group, night.orders * 1.0 / users.users AS rate
  FROM users JOIN night USING (experiment_group)
)
SELECT max(rate) FILTER (experiment_group = 'free_delivery') AS free_delivery,
       max(rate) FILTER (experiment_group = 'control')       AS control,
       100.0 * (max(rate) FILTER (experiment_group = 'free_delivery')
              / max(rate) FILTER (experiment_group = 'control') - 1) AS lift_pct
FROM per_user;
