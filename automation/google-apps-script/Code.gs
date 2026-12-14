/**
 * Current Affairs BD — GitHub Actions scheduler
 * Runs the existing collector workflow on GitHub every 15 minutes.
 *
 * Setup:
 * 1. Add Script Property GITHUB_TOKEN with a fine-grained PAT that has
 *    Actions: Read and write permission for Tanin2001/current-affairs-bd.
 * 2. Run install15MinuteTrigger() once and approve permissions.
 */

const OWNER = "Tanin2001";
const REPO = "current-affairs-bd";
const WORKFLOW = "live-updates.yml";
const BRANCH = "main";
const TOKEN_PROPERTY = "GITHUB_TOKEN";

function install15MinuteTrigger() {
  // Remove only duplicate triggers created for this handler.
  ScriptApp.getProjectTriggers()
    .filter(t => t.getHandlerFunction() === "dispatchCollector")
    .forEach(t => ScriptApp.deleteTrigger(t));

  ScriptApp.newTrigger("dispatchCollector")
    .timeBased()
    .everyMinutes(15)
    .create();

  // Run once immediately so the setup can be tested.
  dispatchCollector();
}

function dispatchCollector() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) {
    console.log("Skipped: previous dispatch is still running.");
    return;
  }

  try {
    const token = PropertiesService.getScriptProperties().getProperty(TOKEN_PROPERTY);
    if (!token) {
      throw new Error("Missing Script Property GITHUB_TOKEN. Add it in Project Settings → Script properties.");
    }

    const url = "https://api.github.com/repos/" + OWNER + "/" + REPO +
      "/actions/workflows/" + WORKFLOW + "/dispatches";

    const response = UrlFetchApp.fetch(url, {
      method: "post",
      contentType: "application/json",
      headers: {
        Authorization: "Bearer " + token,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
      },
      payload: JSON.stringify({ ref: BRANCH }),
      muteHttpExceptions: true
    });

    const status = response.getResponseCode();
    const body = response.getContentText();
    if (status !== 204) {
      throw new Error("GitHub dispatch failed (" + status + "): " + body);
    }

    PropertiesService.getScriptProperties().setProperty(
      "LAST_DISPATCH_UTC", new Date().toISOString()
    );
    console.log("Collector workflow dispatched successfully at " + new Date().toISOString());
  } finally {
    lock.releaseLock();
  }
}

/** Safe status check: does not reveal the GitHub token. */
function schedulerStatus() {
  const props = PropertiesService.getScriptProperties();
  const triggers = ScriptApp.getProjectTriggers()
    .filter(t => t.getHandlerFunction() === "dispatchCollector");
  const status = {
    tokenConfigured: Boolean(props.getProperty(TOKEN_PROPERTY)),
    triggerCount: triggers.length,
    lastDispatchUtc: props.getProperty("LAST_DISPATCH_UTC") || null
  };
  console.log(JSON.stringify(status));
  return status;
}
