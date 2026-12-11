SELECT orders.id , customers.name , orders.amount FROM orders INNER JOIN customers ON orders.customer_id = customers.id WHERE orders.amount >= 100 ;
