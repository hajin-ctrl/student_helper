const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const html=fs.readFileSync("offline.html","utf8");
class Element{
 constructor(){this.children=[];this.selectedIndex=0;this.value=""}
 append(...args){this.children.push(...args)}
 replaceChildren(...args){this.children=args;this.selectedIndex=args.length?0:-1}
 setAttribute(k,v){this[k]=v}scrollIntoView(){}
}
const els=Object.fromEntries([...html.matchAll(/ id="([^"]+)"/g)].map(m=>[m[1],new Element()]));
const document={getElementById:id=>els[id],createElement:()=>new Element()};
const tests=`
assert.equal(el("scenarioGrid").children.length,10);
for(const [id,c] of Object.entries(cards)){
 mode(true);select(id);assert.equal(el("calls").hidden,true);
 el("options").children[1-c.correct].onclick();assert.equal(el("steps").hidden,true);
 el("options").children[c.correct].onclick();assert.equal(el("steps").hidden,false);
 for(let i=0;i<5;i++){el("grade").selectedIndex=i;render();assert.ok(lines().every(Boolean));}
 el("next").onclick();el("next").onclick();assert.equal(el("next").disabled,true);
 mode(false);select(id);assert.equal(el("calls").hidden,false);assert.equal(el("review").hidden,true);
}
mode(true);select("fire");el("options").children[cards.fire.correct].onclick();
assert.equal(revisit.has("fire"),false);
assert.equal(attempts.size,10);
select("quake");el("branch").selectedIndex=2;el("branch").onchange();assert.ok(el("cardText").textContent.includes("외벽"));
assert.deepEqual(Array.from(localSearch("복도에서 연기가 나요")),["fire"]);
console.log("10 scenarios x 5 age groups, quizzes, phone mode, offline search and branching passed")
`;
vm.runInNewContext(html.split("<script>")[1].split("</script>")[0]+tests,{document,window:{},Option:class{},assert,console});
