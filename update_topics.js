const fs = require('fs');
const path = require('path');

const files = [
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f04_writing_workshop\\WritingDesk.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f08_story_mode\\StoryLibrary.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f09_exam_prep\\ExamLobby.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f10_voice_mode\\VoiceMode.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f11_daily_spark\\SparkCard.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f16_game_library\\GamePicker.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f17_formula_forge\\FormulaExplorer.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f18_debate_club\\DebateArena.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f19_time_machine\\TimelineView.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f20_curiosity_corner\\CuriosityPanel.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f06_talent_stage\\TalentStage.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f12_parent_window\\ParentView.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f13_peer_tutor\\PeerTutor.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f14_multilingual\\TranslatorApp.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f22_mindful_pause\\MindfulPause.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\f23_class_radio\\ClassRadio.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\pages\\BrainMapPage.jsx",
  "C:\\Users\\91861\\.gemini\\antigravity\\scratch\\OneBuk\\OneBuk\\frontend\\src\\features\\challenge_arena\\ArenaPage.jsx"
];

for (const file of files) {
  if (!fs.existsSync(file)) {
    console.log("Not found:", file);
    continue;
  }
  let content = fs.readFileSync(file, 'utf8');

  // Skip if already has useTopic
  if (content.includes('useTopic')) continue;

  // 1. Add import after the first import React...
  const relativePath = file.includes('pages\\') ? '../context/TopicContext' : '../../context/TopicContext';
  
  if (content.match(/import React[^;]*;/)) {
    content = content.replace(/(import React[^;]*;)/, `$1\nimport { useTopic } from '${relativePath}';`);
  } else {
    content = `import { useTopic } from '${relativePath}';\n` + content;
  }

  // 2. Add hook call
  // Matches `const ComponentName = (...) => {` or `export default function ComponentName(...) {`
  const componentMatch = content.match(/(const \w+\s*=\s*(?:\([^)]*\)|)\s*=>\s*{|export default function \w+\([^)]*\)\s*{)/);
  if (componentMatch) {
    const componentStart = componentMatch[0];
    content = content.replace(componentStart, `${componentStart}\n  const { activeContext } = useTopic();`);
  } else {
    console.log("Could not find component start in", file);
  }

  // 3. Replace hardcoded strings in JSX or strings
  // Replace 'Electric Circuits' or "Electric Circuits"
  content = content.replace(/['"]Electric Circuits['"]/gi, "(activeContext?.topicLabel || 'Electric Circuits')");
  // Replace 'Electricity' or "Electricity"
  content = content.replace(/['"]Electricity['"]/gi, "(activeContext?.topicLabel || 'Electricity')");
  // Replace 'EC_05' or "EC_05"
  content = content.replace(/['"]EC_05['"]/gi, "(activeContext?.currentConceptId || 'EC_05')");
  
  // Replace JSX text like >Electricity<
  content = content.replace(/>\s*Electricity\s*</gi, ">{activeContext?.topicLabel || 'Electricity'}<");
  content = content.replace(/>\s*Electric Circuits\s*</gi, ">{activeContext?.topicLabel || 'Electric Circuits'}<");

  fs.writeFileSync(file, content);
  console.log(`Updated ${file}`);
}
