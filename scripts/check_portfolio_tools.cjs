// Exercise the same eight templates and policy rules shipped to browsers.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync('index.html','utf8');
const elements = {};
const ctx = {document:{getElementById:id => elements[id] ||= {style:{},value:''}}};
const start = html.indexOf('var TF_TEMPLATES');
assert(start > 0);
vm.runInNewContext(html.slice(start,html.indexOf('</script>',start)),ctx);
assert.equal(Object.keys(ctx.TF_TEMPLATES).length,8);
const fixtures = [
  'variable "db_password" { type = string }',
  'resource "aws_security_group" "demo_db" {}',
  'resource "aws_db_subnet_group" "demo" { subnet_ids = ["subnet-a","subnet-b"] }',
  'resource "aws_iam_role" "demo_lambda" { assume_role_policy = "{}" }'
];
for (const template of Object.values(ctx.TF_TEMPLATES))
  fixtures.push(template('demo').replace('${random_id.suffix.hex}','12345678'));
fs.writeFileSync(process.argv[2],fixtures.join('\n'));
function check(rule,expected) {
  ctx.document.getElementById('iam-input').value = JSON.stringify({Statement:rule});
  ctx.iamAnalyze();
  assert.match(elements['iam-findings'].innerHTML,expected);
}
check({Effect:'Allow',Action:'*',Resource:'*'},/Action.*\*/);
check({Effect:'Allow',NotAction:'iam:*',Resource:'*'},/Allow with NotAction/);
check({Effect:'Allow',Action:'s3:GetObject',NotResource:'*'},/Allow with NotResource/);
check({Effect:'Allow',Action:'iam:PassRole',Resource:'*'},/PassRole detected/);
check({Effect:'Deny',Action:'*',Resource:'*'},/Nothing to analyse/);
check({Effect:'Allow',Action:'s3:*',Resource:'*'},/Broad service wildcard/);
console.log('Portfolio IAM regression cases passed');
