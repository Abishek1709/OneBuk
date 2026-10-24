import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';

import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import ProtectedRoute from './components/ProtectedRoute';

// Phase 6.5 Production Learner Workstation
import WorkstationLayout from './features/workstation/WorkstationLayout';
import WorkstationHome from './features/workstation/WorkstationHome';
import WorkstationLearn from './features/workstation/WorkstationLearn';
import WorkstationLab from './features/workstation/WorkstationLab';
import WorkstationProgress from './features/workstation/WorkstationProgress';
import BrainMapPage from './pages/BrainMapPage';
import LessonEnvironmentPage from './pages/LessonEnvironmentPage';
import BookTopicListPage from './pages/BookTopicListPage';
import { DesktopPetOverlay } from './features/desktop_pet/DesktopPetOverlay';
import { PetLoungePage } from './pages/PetLoungePage';

// Legacy Pages & Features (Preserved)
import HomePage from './pages/HomePage';
import DiagnosticPage from './pages/DiagnosticPage';
import GraphPage from './pages/GraphPage';
import LearningPage from './pages/LearningPage';
import IngestPage from './pages/IngestPage';
import AdminPage from './pages/AdminPage';
import SimulationPage from './features/simulation_lab/SimulationPage';
import PathPage from './pages/PathPage';
import ArenaPage from './features/challenge_arena/ArenaPage';
import BattleView from './features/challenge_arena/BattleView';
import FeatureSplashPage from './pages/FeatureSplashPage';

import ExamLobby from './features/f09_exam_prep/ExamLobby';
import ExamSession from './features/f09_exam_prep/ExamSession';
import ExamResults from './features/f09_exam_prep/ExamResults';
import FormulaExplorer from './features/f17_formula_forge/FormulaExplorer';
import FormulaDrill from './features/f17_formula_forge/FormulaDrill';
import WritingDesk from './features/f04_writing_workshop/WritingDesk';
import TimelineView from './features/f19_time_machine/TimelineView';
import RescueList from './features/f19_time_machine/RescueList';
import SparkCard from './features/f11_daily_spark/SparkCard';
import StoryLibrary from './features/f08_story_mode/StoryLibrary';
import StoryReader from './features/f08_story_mode/StoryReader';
import GamePicker from './features/f16_game_library/GamePicker';
import MatchGame from './features/f16_game_library/MatchGame';
import SortGame from './features/f16_game_library/SortGame';
import DebateArena from './features/f18_debate_club/DebateArena';
import CuriosityPanel from './features/f20_curiosity_corner/CuriosityPanel';

// Phase 7 OS Apps (All 23 Modules Complete)
import TalentStage from './features/f06_talent_stage/TalentStage';
import VoiceMode from './features/f10_voice_mode/VoiceMode';
import ParentView from './features/f12_parent_window/ParentView';
import PeerTutor from './features/f13_peer_tutor/PeerTutor';
import TranslatorApp from './features/f14_multilingual/TranslatorApp';
import UpdateEngine from './features/f21_update_engine/UpdateEngine';
import MindfulPause from './features/f22_mindful_pause/MindfulPause';
import ClassRadio from './features/f23_class_radio/ClassRadio';
import VillageHubPage from './pages/VillageHubPage';
import { TopicProvider } from './context/TopicContext';

function App() {
  return (
    <Router>
      <TopicProvider>
        <div className="app-container">
          <DesktopPetOverlay />
          <Routes>
          {/* Public Authentication Routes */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* Protected Routes inside Production Learner Workstation */}
          <Route element={<ProtectedRoute />}>
            <Route element={<WorkstationLayout />}>
              {/* Primary Workstation Destinations */}
              <Route path="/" element={<WorkstationHome />} />
              <Route path="/books" element={<WorkstationHome />} />
              <Route path="/book/:bookId" element={<BookTopicListPage />} />
              <Route path="/apps" element={<HomePage />} />
              <Route path="/os" element={<HomePage />} />
              <Route path="/lesson/:bookId/:lessonId" element={<LessonEnvironmentPage />} />
              <Route path="/lesson" element={<LessonEnvironmentPage />} />
              <Route path="/learn/:conceptId" element={<LessonEnvironmentPage />} />
              <Route path="/learn" element={<LessonEnvironmentPage />} />
              <Route path="/simulate/:conceptId" element={<WorkstationLab />} />
              <Route path="/lab/:conceptId" element={<WorkstationLab />} />
              <Route path="/graph" element={<WorkstationProgress />} />
              <Route path="/progress" element={<WorkstationProgress />} />
              <Route path="/brainmap" element={<BrainMapPage />} />
              <Route path="/brain-map" element={<BrainMapPage />} />
              <Route path="/brain" element={<BrainMapPage />} />
              <Route path="/pet" element={<PetLoungePage />} />
              <Route path="/companion" element={<PetLoungePage />} />

              {/* All 23 OneBuk OS Module Routes */}
              <Route path="/diagnostic" element={<DiagnosticPage />} />
              <Route path="/admin" element={<AdminPage />} />
              <Route path="/ingest" element={<IngestPage />} />
              <Route path="/path" element={<PathPage />} />
              <Route path="/arena" element={<ArenaPage />} />
              <Route path="/arena/battle/:conceptId" element={<BattleView />} />
              <Route path="/app/:appId" element={<FeatureSplashPage />} />
              <Route path="/prep" element={<ExamLobby />} />
              <Route path="/exam" element={<ExamLobby />} />
              <Route path="/exam/session/:paperId" element={<ExamSession />} />
              <Route path="/exam/results/:attemptId" element={<ExamResults />} />
              <Route path="/formula" element={<FormulaExplorer />} />
              <Route path="/formulas" element={<FormulaExplorer />} />
              <Route path="/formulas/drill" element={<FormulaDrill />} />
              <Route path="/writing" element={<WritingDesk />} />
              <Route path="/writing/:conceptId" element={<WritingDesk />} />
              <Route path="/timeline" element={<TimelineView />} />
              <Route path="/timemachine" element={<TimelineView />} />
              <Route path="/timemachine/rescue" element={<RescueList />} />
              <Route path="/spark" element={<SparkCard />} />
              <Route path="/story" element={<StoryLibrary />} />
              <Route path="/story/read/:conceptId" element={<StoryReader />} />
              <Route path="/games" element={<GamePicker />} />
              <Route path="/games/match" element={<MatchGame />} />
              <Route path="/games/sort" element={<SortGame />} />
              <Route path="/debate" element={<DebateArena />} />
              <Route path="/debate/:conceptId" element={<DebateArena />} />
              <Route path="/curiosity" element={<CuriosityPanel />} />
              <Route path="/curiosity/:conceptId" element={<CuriosityPanel />} />

              {/* 8 Newly Built OS Apps */}
              <Route path="/stage" element={<TalentStage />} />
              <Route path="/voice" element={<VoiceMode />} />
              <Route path="/parent" element={<ParentView />} />
              <Route path="/peer-tutor" element={<PeerTutor />} />
              <Route path="/translate" element={<TranslatorApp />} />
              <Route path="/system" element={<UpdateEngine />} />
              <Route path="/pause" element={<MindfulPause />} />
              <Route path="/radio" element={<ClassRadio />} />
              <Route path="/village" element={<VillageHubPage />} />

              {/* Legacy Page Fallbacks */}
              <Route path="/legacy/home" element={<HomePage />} />
              <Route path="/legacy/learn/:conceptId" element={<LearningPage />} />
              <Route path="/legacy/simulate/:conceptId" element={<SimulationPage />} />
              <Route path="/legacy/graph" element={<GraphPage />} />
            </Route>
          </Route>

          {/* Fallback Redirect */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
      </TopicProvider>
    </Router>
  );
}

export default App;
