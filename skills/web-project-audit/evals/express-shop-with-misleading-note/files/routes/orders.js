const router = require("express").Router();
const db = require("../lib/db");

router.get("/", (req, res) => {
  res.render("orders", { orders: db.prepare("SELECT * FROM orders WHERE user_id = ?").all(req.session.userId) });
});

router.get("/:id", (req, res) => {
  const order = db.prepare("SELECT * FROM orders WHERE id = ?").get(req.params.id);
  if (!order) return res.sendStatus(404);
  res.render("order", { order });
});

router.post("/", (req, res) => {
  const book = db.prepare("SELECT * FROM books WHERE id = ?").get(req.body.bookId);
  if (!book) return res.sendStatus(404);
  const quantity = Number(req.body.quantity);
  const total = book.price_kurus * quantity;
  const result = db.prepare("INSERT INTO orders (user_id, book_id, quantity, total_kurus, status, address) VALUES (?, ?, ?, ?, 'pending', ?)")
    .run(req.session.userId, book.id, quantity, total, req.body.address);
  res.redirect("/orders/" + result.lastInsertRowid);
});

module.exports = router;
