(() => {
  "use strict";

  const motifs = ["moth", "window", "lamp", "leaf", "moon", "flight", "seed", "none"];
  const themes = ["citrus", "ivory", "night"];

  function defaults() {
    return {
      version: 1,
      pages: [
        {
          title: "夜蛾来信",
          body: "寄给还亮着灯的那扇窗。",
          motif: "moth",
          theme: "citrus"
        },
        {
          title: "送信的人",
          body: "夜蛾停在窗扣上，背着半片卷起来的叶子。我给它开了窗。",
          motif: "window",
          theme: "ivory"
        },
        {
          title: "借一点光",
          body: "我把灯芯拧亮一点。叶脉间夹着一粒种子，还有外婆的字。",
          motif: "lamp",
          theme: "night"
        },
        {
          title: "叶上的字",
          body: "「河这头的花开了。分你一粒，等你那头也开。」",
          motif: "leaf",
          theme: "citrus"
        },
        {
          title: "隔河相望",
          body: "我望过河去。外婆的窗子早熄了，月亮还替她坐在屋顶。",
          motif: "moon",
          theme: "night"
        },
        {
          title: "回程",
          body: "我在叶背写了个「好」。夜蛾带着回信过河，迎面飞来清早的第一只燕子。",
          motif: "flight",
          theme: "ivory"
        },
        {
          title: "天亮以后",
          body: "我把种子埋进窗台的空盆。浇完水，指甲缝里也收了一点春泥。",
          motif: "seed",
          theme: "citrus"
        },
        {
          title: "收件人",
          body: "开花那晚，我把灯搬回窗边。送信的小客人，请进。",
          motif: "moth",
          theme: "night"
        }
      ]
    };
  }

  function hasFields(value, fields) {
    return value !== null && typeof value === "object" && !Array.isArray(value)
      && Object.keys(value).length === fields.length
      && fields.every(field => Object.prototype.hasOwnProperty.call(value, field));
  }

  function valid(book) {
    if (!hasFields(book, ["version", "pages"]) || book.version !== 1
        || !Array.isArray(book.pages) || book.pages.length !== 8) {
      return false;
    }
    for (const page of book.pages) {
      if (!hasFields(page, ["title", "body", "motif", "theme"])
          || typeof page.title !== "string" || page.title.length > 24 || /[\r\n\u2028\u2029]/.test(page.title)
          || typeof page.body !== "string" || page.body.length > 100
          || !motifs.includes(page.motif) || !themes.includes(page.theme)) {
        return false;
      }
    }
    return true;
  }

  function cells() {
    return [5, 4, 3, 2, 6, 7, 8, 1].map((page, index) => ({
      page,
      rotation: index < 4 ? 180 : 0
    }));
  }

  const api = { defaults, valid, cells };
  globalThis.FoldModel = api;
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
})();
