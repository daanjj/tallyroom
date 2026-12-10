/* The consent-questions plugin (plugins/consent-questions, uploaded to claude.ai) carries a copy of the project skill
   (.claude/skills/consent-questions). They must stay the same: change the skill, then copy it into the plugin. */
const test=require("node:test"), assert=require("node:assert"), fs=require("fs"), path=require("path");
const root=path.join(__dirname,".."), skill=path.join(root,".claude/skills/consent-questions"), plugin=path.join(root,"plugins/consent-questions");
test("the plugin's skill files match the project skill", ()=>{
  const files=fs.readdirSync(skill).sort();
  assert.deepStrictEqual(fs.readdirSync(path.join(plugin,"skills/consent-questions")).sort(), files);
  for(const f of files) assert.strictEqual(fs.readFileSync(path.join(plugin,"skills/consent-questions",f),"utf8"), fs.readFileSync(path.join(skill,f),"utf8"), f+" differs: copy .claude/skills/consent-questions into the plugin");
});
test("the plugin manifest names the plugin and has a version", ()=>{
  const m=JSON.parse(fs.readFileSync(path.join(plugin,".claude-plugin/plugin.json"),"utf8"));
  assert.strictEqual(m.name,"consent-questions"); assert.match(m.version,/^\d+\.\d+\.\d+$/);
});
