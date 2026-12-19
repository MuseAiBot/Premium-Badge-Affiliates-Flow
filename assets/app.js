// Premium Badge Flow — stage explorer + counters. No tracking, no network calls.
(function () {
  "use strict";

  var STAGES = [
    {
      n: "01", name: "FREE BADGES", color: "#e8e0cc", earn: "THE HABIT",
      head: "125 badges. Free forever. No card, no catch.",
      body: "First post. First repo. First wiki edit. First streak. Every FED surface hands out real, countable wins from minute one — and free means free forever: earning, keeping, and pinning these badges never goes behind a paywall.",
      facts: ["125 free badges", "31 in the V1 starter set", "Bronze firsts in one session"]
    },
    {
      n: "02", name: "ACHIEVEMENTS", color: "#4ade80", earn: "THE IDENTITY",
      head: "XP once, at unlock. Levels 1 to 50. Rarity measured, not claimed.",
      body: "No login XP. No view XP. No repeat XP. A badge unlocks once, pays its XP once, and stays earned forever. Bronze is a session, Silver is weeks, Gold is mastery — and rarity is the real share of eligible profiles who earned it, reviewed quarterly.",
      facts: ["13,355 XP in the catalog", "Level 50 at 12,764 XP", "Only 6 Legendary badges exist"]
    },
    {
      n: "03", name: "FREE TRIAL", color: "#40d2eb", earn: "THE TRUST",
      head: "Taste premium before paying a cent.",
      body: "The trial opens the premium showcase — more pins, the hero slot, the premium lanes — so the value is felt, not promised. Trial length and terms are decision pending; what is not pending is the rule: no card games, no fake achievements, nothing earned in the trial is held hostage.",
      facts: ["Premium showcase preview", "12 pins + 1 hero slot", "Terms: decision pending"]
    },
    {
      n: "04", name: "PREMIUM", color: "#a76eff", earn: "THE NAME",
      head: "9 premium badges. Subscription unlocks the lane. The action earns the badge.",
      body: "FED FOUNDER. FED INSIDER. FED LIFER. Premium is a name and a showcase, never power: it buys no free achievements, no game advantage, no moderation immunity. Builder Pro still needs the merges. Social Pro still needs the helpful actions — and zero strikes.",
      facts: ["9 premium badges", "Founder numbered 001–100", "Never re-sold, never faked"]
    },
    {
      n: "05", name: "SUBSCRIBER / DONATOR", color: "#e8b84b", earn: "THE SUPPORT",
      head: "One checkout. One subscription. Every surface.",
      body: "fedpromptly.com/shop is the only checkout in the whole system — subscription only, no second checkout hiding on any surface. Subscribers and donators fund the build and wear the name everywhere: wiki, Git-fed, Social, Mail, 3+3, and the game. Price: decision pending.",
      facts: ["One checkout: fedpromptly.com/shop", "Subscription only", "Price: decision pending"]
    }
  ];

  function el(id) { return document.getElementById(id); }

  function renderStage(i) {
    var s = STAGES[i];
    el("stage-num").textContent = s.n;
    el("stage-num").style.color = s.color;
    el("stage-name").textContent = s.name;
    el("stage-earn").textContent = "EARNS " + s.earn;
    el("stage-earn").style.borderColor = s.color;
    el("stage-earn").style.color = s.color;
    el("stage-head").textContent = s.head;
    el("stage-body").textContent = s.body;
    el("stage-facts").innerHTML = s.facts.map(function (f) {
      return '<li><span style="color:' + s.color + '">▸</span> ' + f + "</li>";
    }).join("");
    var btns = document.querySelectorAll(".stage-btn");
    btns.forEach(function (b, j) {
      b.classList.toggle("active", j === i);
      b.style.borderColor = j === i ? STAGES[j].color : "";
      b.style.color = j === i ? STAGES[j].color : "";
    });
    var bar = el("flow-progress");
    if (bar) { bar.style.width = ((i + 1) / STAGES.length * 100) + "%"; bar.style.background = s.color; }
  }

  document.querySelectorAll(".stage-btn").forEach(function (b, i) {
    b.addEventListener("click", function () { renderStage(i); });
  });
  renderStage(0);

  // Animated counters when scrolled into view.
  function animateCount(node) {
    var target = parseInt(node.getAttribute("data-count"), 10);
    var start = null;
    function step(ts) {
      if (!start) start = ts;
      var t = Math.min((ts - start) / 1200, 1);
      node.textContent = Math.round(target * (1 - Math.pow(1 - t, 3))).toLocaleString("en-US");
      if (t < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { animateCount(e.target); io.unobserve(e.target); }
      });
    }, { threshold: 0.4 });
    document.querySelectorAll("[data-count]").forEach(function (n) { io.observe(n); });
  } else {
    document.querySelectorAll("[data-count]").forEach(animateCount);
  }
})();
