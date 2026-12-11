/* The tallyroom-questions plugin (plugins/tallyroom-questions, uploaded to claude.ai) carries a copy of the project skill
   (.claude/skills/tallyroom-questions). They must stay the same: change the skill, then copy it into the plugin. */
const test=require("node:test"), assert=require("node:assert"), fs=require("fs"), path=require("path");
const root=path.join(__dirname,".."), skill=path.join(root,".claude/skills/tallyroom-questions"), plugin=path.join(root,"plugins/tallyroom-questions");
test("the plugin's skill files match the project skill", ()=>{
  const files=fs.readdirSync(skill).sort();
  assert.deepStrictEqual(fs.readdirSync(path.join(plugin,"skills/tallyroom-questions")).sort(), files);
  for(const f of files) assert.strictEqual(fs.readFileSync(path.join(plugin,"skills/tallyroom-questions",f),"utf8"), fs.readFileSync(path.join(skill,f),"utf8"), f+" differs: copy .claude/skills/tallyroom-questions into the plugin");
});
test("the plugin manifest names the plugin and has a version", ()=>{
  const m=JSON.parse(fs.readFileSync(path.join(plugin,".claude-plugin/plugin.json"),"utf8"));
  assert.strictEqual(m.name,"tallyroom-questions"); assert.match(m.version,/^\d+\.\d+\.\d+$/);
});

/* the skill's script writes files that Tallyroom's own importer reads back whole: every type, no skipped questions, no editor problems */
test("make_questions.py writes a file that Create from file accepts", {skip: require("child_process").spawnSync("python3",["--version"]).status!==0 && "python3 not found"}, ()=>{
  const C=require("../js/core.js"), os=require("os"), cp=require("child_process"), dir=fs.mkdtempSync(path.join(os.tmpdir(),"tq-")), run=(...a)=>cp.spawnSync("python3",[path.join(skill,"make_questions.py"),...a],{encoding:"utf8"});
  const spec={name:"All types", named:"random", questions:[{text:"Scale", kind:"scale"}, {text:"Light", kind:"consent"}, {text:"Pick", kind:"options", options:["A","B","C"], comment:{ask:"some", options:["B",3], required:true, prompt:"Why?"}},
    {text:"Two", kind:"dilemma", options:["A","B"]}, {text:"Order", kind:"ranker", options:["A","B","C"]}, {text:"Dots", kind:"voter", options:["A","B","C"], votes:5, multi:true}, {text:"Split", kind:"weights", options:["A","B"]}, {text:"Why", kind:"open"}]};
  fs.writeFileSync(path.join(dir,"spec.json"), JSON.stringify(spec));
  const r=run(path.join(dir,"spec.json"), path.join(dir,"out.json")); assert.strictEqual(r.status, 0, r.stderr);
  const file=JSON.parse(fs.readFileSync(path.join(dir,"out.json"),"utf8")), imp=C.parseQuestionsFile(file), f=C.filterForCategory(file.set.category, imp.questions);
  assert.strictEqual(file.set.category, "generic"); assert.strictEqual(C.normMeta(file.set).named, "random");
  assert.deepStrictEqual(f.kept.map(C.kindOf), ["scale","consent","options","dilemma","ranker","voter","weights","open"]); assert.deepStrictEqual(C.questionProblems(imp.questions), []);
  assert.deepStrictEqual(imp.questions[2].comment, {ask:"some", options:[2,3], required:true, prompt:"Why?"}); assert.strictEqual(imp.questions[5].votes, 5); assert.strictEqual(imp.questions[5].multi, true);
  fs.writeFileSync(path.join(dir,"lines.txt"), "- One\n2. Two\n");
  assert.strictEqual(run(path.join(dir,"lines.txt"), path.join(dir,"c.json")).status, 0);
  const c=JSON.parse(fs.readFileSync(path.join(dir,"c.json"),"utf8")); assert.strictEqual(c.set.category, "consent"); assert.deepStrictEqual(c.questions.map(q=>q.text), ["One","Two"]);
  fs.writeFileSync(path.join(dir,"bad.json"), JSON.stringify({questions:[{text:"x", kind:"dilemma", options:["a","b","c"]}]}));
  const bad=run(path.join(dir,"bad.json"), path.join(dir,"bad-out.json")); assert.notStrictEqual(bad.status, 0); assert.ok(!fs.existsSync(path.join(dir,"bad-out.json")));
});
