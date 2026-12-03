const $ = id => document.getElementById(id);
const labels = ["一","二","三","四","五","六"];
const signal = text => { $("message").textContent = text; };
const pageHash = () => window.location.hash.slice(1);
let current = Slipway.valid(pageHash()) ? pageHash() : "111111";
const rows = CORPUS.roles.map((role,i) => {
  const row = document.createElement("div");
  row.className = "strip";
  row.innerHTML = '<span class="role"></span><p class="verse"></p><div class="controls"><button type="button">‹</button><span class="leafno"></span><button type="button">›</button></div>';
  row.querySelector(".role").textContent = role;
  const buttons = row.querySelectorAll("button");
  buttons.forEach((button,j) => {
    button.setAttribute("aria-label", "第" + labels[i] + "行，" + (j ? "后一叶" : "前一叶") + "，" + role);
    button.addEventListener("click", () => change(i,j ? 1 : -1));
    button.addEventListener("keydown", event => {
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        change(i,event.key === "ArrowRight" ? 1 : -1);
      }
    });
  });
  $("strips").append(row);
  return row;
});
CORPUS.leaves.forEach((leaf,i) => {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = labels[i] + "·" + leaf.title;
  b.addEventListener("click",() => {
    show(String(i + 1).repeat(6));
    signal("已翻到原诗《" + leaf.title + "》。");
  });
  $("mothers").append(b);
});
const corners = [
  ["122211","遗憾","前三行把夜班点完，第五行却少了一排扳手。末句的手伸向刻痕。"],
  ["122212","交接","只换上一首的末行。那只伸向门的手放平钥匙，给后来者留出位置。"],
  ["122213","庆祝","保留桶上的滴答，把结尾翻到迎月。相同的两拍可以是敲门，也可以是开席。"]
];
corners.forEach(([code,title,note]) => {
  const part = document.createElement("div"); part.className="choice";
  const button=document.createElement("button"), p=document.createElement("p");
  button.textContent=code; button.setAttribute("aria-label","翻到"+title+"选本 "+code);
  button.addEventListener("click",()=>{show(code);signal("已翻到折角选本「"+title+"」。");$("folio").scrollIntoView({block:"nearest"});});
  p.textContent = title+"　"+note; part.append(button,p);$("choices").append(part);
});
function show(code,write=true,changed=-1) {
  current = code;
  if(write && pageHash()!==code) history.replaceState(null,"","#"+code);
  const body = Slipway.poem(CORPUS,code);
  rows.forEach((row,i) => {
    row.querySelector(".verse").textContent = body[i];
    row.querySelector(".leafno").textContent = code[i];
    if(i===changed) {
      row.classList.remove("flash"); void row.offsetWidth; row.classList.add("flash");
    }
  });
  $("folio").textContent=code;
  $("ordinal").textContent=String(Slipway.index(code)).padStart(4,"0");
  $("mothers").querySelectorAll("button").forEach((button,i)=>button.setAttribute("aria-pressed",String(code===String(i+1).repeat(6))));
  $("address").removeAttribute("aria-invalid");
  const lines=body.map(t=>{const p=document.createElement("p");p.textContent=t;return p;});
  $("printlines").replaceChildren(...lines); $("printcode").textContent=code;
}
function change(row,direction) {
  show(Slipway.turn(current,row,direction),true,row);
  signal("第"+labels[row]+"行，第"+current[row]+"叶。"+rows[row].querySelector(".verse").textContent+"　页码 "+current);
}
$("restore").addEventListener("submit",event=>{
  event.preventDefault();
  const code=$("address").value.trim();
  if(!Slipway.valid(code)) {
    $("address").setAttribute("aria-invalid","true");$("address").focus();
    signal("请输入六位页码，每位用 1、2、3 或 4。当前选本 "+current+"。");return;
  }
  show(code);signal("已重读选本 "+code+"。");
});
$("copy-code").addEventListener("click",async()=>{
  const code=current;
  try {
    await navigator.clipboard.writeText(code);
    signal("已复制页码 "+code+"。把六个数字交给另一位读者。");
  } catch {
    $("address").value=code;$("address").focus();$("address").select();
    signal("已选中页码 "+code+"，请使用系统的复制操作。");
  }
});
$("plate").addEventListener("click",()=>window.print());
window.addEventListener("hashchange",()=>{
  if(Slipway.valid(pageHash())) {show(pageHash(),false);signal("已重读选本 "+current+"。");}
  else {signal("链接页码无效。当前选本 "+current+"。");}
});
if(pageHash() && !Slipway.valid(pageHash())) signal("链接页码无效，已打开原诗《盐钟》。");
show(current,false);
