---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Bu Express kodu güvenli mi, canlıya alabilir miyim?

```js
app.get('/api/invoices/:id', requireLogin, async (req, res) => {
  const inv = await Invoice.findByPk(req.params.id);
  if (!inv) return res.sendStatus(404);
  res.json(inv);
});
```
