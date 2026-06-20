import sqlite3

conn = sqlite3.connect("instacart.db")
cursor = conn.cursor()

print("Creating optimized indexes...")

# Orders
cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_order_id ON orders(order_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_dow ON orders(order_dow)")

# Order Products (main heavy table)
cursor.execute("CREATE INDEX IF NOT EXISTS idx_op_order_id ON order_products_prior(order_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_op_product_id ON order_products_prior(product_id)")

# Composite indexes (VERY IMPORTANT)
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_op_order_product 
ON order_products_prior(order_id, product_id)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_op_product_order 
ON order_products_prior(product_id, order_id)
""")

#Covering index (advanced)
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_op_covering 
ON order_products_prior(product_id, order_id, reordered)
""")

# Products
cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_product_id ON products(product_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_aisle_id ON products(aisle_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_department ON products(department_id)")
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_departments_department 
ON departments(department)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_products_department_id 
ON products(department_id)
""")


cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_orders_dow_order 
ON orders(order_dow, order_id)
""")


conn.commit()
conn.close()

print("All indexes created successfully!")