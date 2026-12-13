//I had Gemeni generate this sorry :(

function doGet(e) {
  const template = HtmlService.createTemplateFromFile('Confirm');
  template.params = JSON.stringify(e.parameter || {});
  return template.evaluate()
    .setTitle('Confirm Paper Reaction')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

function submitToGoogleForm(params) {
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
  
  const paperId = params.paper_id || '';
  const reaction = params.reaction || params.response || '';
  
  sheet.appendRow([new Date(), paperId, reaction]);
  return true;
}
