const stage = (pieces, side) => {
  const board=Array(25).fill(0);
  pieces.forEach(([pos,stone])=>board[pos]=stone);
  return {board,side,winner:0,reason:''};
};
export const lessons = [
  {name:'给前锋让路', english:'An open lane', state:stage([[6,1],[7,3],[18,6],[20,-2],[21,-5]],1), roll:1, from:6, to:7,
   prompt:'用 B2 的 1 号收掉 C2 的己方 3 号，再预测远端 6 号的行动机会。',
   question:'若棋子数保持不变，6 号可在哪些骰面上行动？',
   options:['4、5、6','2、3、4、5、6','只有 6'], answer:1,
   explanation:'3 号在场时，6 号接 4、5、6。3 号离场后，2 到 5 的上邻都变成 6 号。它的机会从 3/6 增至 5/6。'},
  {name:'共享一个缺号', english:'A shared opening',state:stage([[18,-2],[12,-4],[6,-5],[4,1],[9,6]],-1), roll:2, from:18,to:12,
   prompt:'白瓷从 D4 走到 C3，收回自己的 4 号。观察 2 号与 5 号之间的空档。',
   question:'若此后白瓷掷到 3，哪些棋子可选？',
   options:['只有 2 号','只有 5 号','2 号和 5 号'], answer:2,
   explanation:'原来掷 3 可选 2 或 4。收掉 4 后，3 的下邻是 2，上邻是 5，即使相距不同也都可选。两枚棋各自的机会可以重叠。'},
  {name:'抢先的一步', english:'One move too late',state:stage([[0,2],[6,5],[18,6],[5,-4]],1),roll:2,from:0,to:5,
   prompt:'收 B2 的己方 5 号可扩大 6 号的机会，但白瓷已逼近 A1。请为琥珀走出本手致胜棋。',
   question:'若刚才改收己方 5 号，白瓷最快多久可取胜？',
   options:['下一手就能赢','至少要两手','要先掷出 4'],answer:0,
   explanation:'收 B2 后，6 号从 1/6 增到 4/6，但白瓷只余 4 号，可免掷从 A2 走到 A1。实战应在 A2 吃掉白瓷的最后一枚棋。'}
];
