CREATE TABLE orders (
  order_id SERIAL PRIMARY KEY,
  customer_id INT NOT NULL,
  amount NUMERIC(10,2) NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Insert 5000 rows of historical data
INSERT INTO orders(customer_id, amount, status)
SELECT
  floor(random()*1000),
  random()*100,
  'PENDING'
FROM generate_series(1,5000);