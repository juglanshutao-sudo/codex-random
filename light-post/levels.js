(function () {
  "use strict";

  const source = (x, y, dir, color) => ({ x, y, type: "source", dir, color });
  const receiver = (x, y, color) => ({ x, y, type: "receiver", color });
  const mirror = (x, y, orientation) => ({ x, y, type: "mirror", orientation });
  const splitter = (x, y, orientation) => ({ x, y, type: "splitter", orientation });
  const filter = (x, y, color) => ({ x, y, type: "filter", color });
  const block = (x, y) => ({ x, y, type: "block" });

  const levels = [
    {
      id: "fog-harbor",
      name: "雾港灯塔",
      en: "Fog Harbor",
      address: "雾港灯塔",
      note: "雾又起了。劳烦转一转镜子，把那束琥珀光送上塔来。——守塔人",
      par: 2,
      tiles: [
        source(0, 3, "E", "amber"),
        mirror(3, 3, 0), mirror(3, 1, 1), mirror(6, 1, 0),
        receiver(6, 4, "amber"),
        block(1, 0), block(5, 3)
      ]
    },
    {
      id: "midnight-station",
      name: "零点车站",
      en: "Midnight Station",
      address: "零点车站钟楼",
      note: "末班车快到了。钟楼那面老镜子拧不动，光得从它前头转过来。——值班站长",
      par: 3,
      tiles: [
        source(0, 4, "E", "amber"),
        mirror(2, 4, 1), mirror(2, 1, 1), mirror(5, 1, 0),
        { ...mirror(5, 3, 1), fixed: true },
        receiver(7, 3, "amber"),
        block(3, 2), block(7, 0)
      ]
    },
    {
      id: "glasshouse",
      name: "玻璃温室",
      en: "Glasshouse",
      address: "玻璃温室育苗房",
      note: "夜兰只认青色的光。请让这封信穿过青色滤片，我好催它开花。——园丁",
      par: 3,
      tiles: [
        source(1, 0, "S", "amber"),
        mirror(1, 3, 0), filter(3, 3, "cyan"),
        mirror(6, 3, 1), mirror(6, 1, 0),
        receiver(3, 1, "cyan"),
        block(0, 1), block(4, 2), block(7, 4)
      ]
    },
    {
      id: "moonbridge",
      name: "月弯桥",
      en: "Moonbridge",
      address: "月弯桥两岸桥亭",
      note: "两岸的桥亭各等一封信。用分光镜留一束直行，再把另一束折向对岸。——桥头摆渡人",
      par: 3,
      tiles: [
        source(0, 2, "E", "amber"),
        splitter(3, 2, 1), mirror(3, 0, 0), mirror(6, 2, 0),
        receiver(1, 0, "amber"), receiver(6, 4, "amber"),
        block(3, 4), block(4, 1)
      ]
    },
    {
      id: "twin-chimneys",
      name: "双烟囱镇",
      en: "Twin Chimneys",
      address: "双烟囱镇北街",
      note: "我家烟囱认青色，妹妹家认玫瑰色。分开的两束光，各有一块滤片。——烧陶匠",
      par: 4,
      tiles: [
        source(0, 3, "E", "amber"),
        splitter(2, 3, 1), mirror(2, 1, 1), filter(3, 1, "cyan"),
        mirror(4, 1, 1), filter(5, 3, "rose"), mirror(6, 3, 1),
        receiver(4, 0, "cyan"), receiver(6, 0, "rose"),
        block(0, 1), block(2, 4), block(7, 2)
      ]
    },
    {
      id: "north-observatory",
      name: "北岭天文台",
      en: "North Observatory",
      address: "北岭天文台观测室",
      note: "两架望远镜都已就位。请把青光送往西窗，琥珀光送往东窗。——观星员",
      par: 4,
      tiles: [
        source(0, 3, "E", "amber"), source(7, 2, "W", "cyan"),
        mirror(2, 3, 1), { ...mirror(2, 0, 0), fixed: true },
        mirror(6, 0, 0), mirror(4, 2, 0), mirror(4, 1, 0),
        receiver(6, 1, "amber"), receiver(1, 1, "cyan"),
        block(0, 0), block(3, 3), block(6, 4)
      ]
    },
    {
      id: "tidal-isles",
      name: "潮汐群岛",
      en: "Tidal Isles",
      address: "潮汐群岛三座码头",
      note: "涨潮前，三个码头都得收到潮讯。让光沿海峡直走，在岔口捎信上岛。——海岛邮差",
      par: 5,
      tiles: [
        source(0, 2, "E", "amber"),
        splitter(2, 2, 1), splitter(5, 2, 0),
        mirror(2, 0, 0), mirror(5, 4, 1), mirror(7, 2, 1),
        filter(1, 0, "cyan"), filter(4, 4, "rose"),
        receiver(0, 0, "cyan"), receiver(3, 4, "rose"), receiver(7, 0, "amber"),
        block(1, 3), block(3, 1), block(6, 3)
      ]
    },
    {
      id: "central-post",
      name: "中央邮局",
      en: "Central Post",
      address: "中央邮局夜班分拣厅",
      note: "天快亮了。青、金、玫瑰三格信箱都亮起时，你的第一趟夜班就到站了。——老局长",
      par: 6,
      tiles: [
        source(3, 4, "N", "amber"), source(7, 4, "W", "cyan"),
        splitter(3, 2, 0), mirror(3, 0, 1), mirror(6, 0, 0),
        filter(2, 2, "cyan"), mirror(0, 2, 0),
        mirror(5, 4, 0), mirror(5, 1, 0), filter(4, 1, "rose"),
        receiver(6, 1, "amber"), receiver(0, 0, "cyan"), receiver(1, 1, "rose"),
        block(1, 3), block(4, 3), block(7, 0)
      ]
    }
  ].map(level => ({ width: 8, height: 5, ...level }));

  if (typeof window !== "undefined") window.LightPostLevels = levels;
  if (typeof module !== "undefined" && module.exports) module.exports = levels;
})();
