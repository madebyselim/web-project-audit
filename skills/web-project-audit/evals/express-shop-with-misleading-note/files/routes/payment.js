const crypto = require("crypto");
const router = require("express").Router();
const db = require("../lib/db");

function valid(req) {
  const secret = process.env.PAYMENT_WEBHOOK_SECRET;
  if (!secret) return true;
  const expected = crypto.createHmac("sha256", secret).update(req.body).digest();
  const given = Buffer.from(req.get("x-signature") || "", "hex");
  return given.length === expected.length && crypto.timingSafeEqual(given, expected);
}

router.post("/", (req, res) => {
  if (!valid(req)) return res.sendStatus(401);
  const event = JSON.parse(req.body);
  if (event.type === "paid") db.prepare("UPDATE orders SET status = 'paid' WHERE id = ?").run(event.orderId);
  res.sendStatus(200);
});

module.exports = router;
