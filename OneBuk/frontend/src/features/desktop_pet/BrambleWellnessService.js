/**
 * BrambleWellnessService - Wellness, Hydration & Ergonomic Sentinel
 * Tracks hydration intake, 20-20-20 eye strain breaks, and posture resets.
 * Persists historical trends to localStorage to reward daily wellness streaks.
 */

const STORAGE_KEY = 'onebuk_bramble_wellness';

export class BrambleWellnessService {
  constructor() {
    this.state = this.loadFromStorage();
  }

  loadFromStorage() {
    try {
      if (typeof window !== 'undefined' && window.localStorage) {
        const saved = window.localStorage.getItem(STORAGE_KEY);
        if (saved) {
          const data = JSON.parse(saved);
          const today = new Date().toISOString().slice(0, 10);
          if (data.date === today) {
            return data;
          }
        }
      }
    } catch (e) {
      console.warn('Could not load wellness data from localStorage', e);
    }

    // Default Fresh Day State
    return {
      date: new Date().toISOString().slice(0, 10),
      waterCount: 0,
      waterGoal: 8,
      stretchCount: 0,
      stretchGoal: 6,
      breaksCompleted: 0,
      snoozeCount: 0,
      streakDays: 1,
      lastWaterTimestamp: null,
      lastStretchTimestamp: null
    };
  }

  saveToStorage() {
    try {
      if (typeof window !== 'undefined' && window.localStorage) {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(this.state));
      }
    } catch (e) {
      console.warn('Could not save wellness data to localStorage', e);
    }
  }

  logWaterIntake() {
    this.state.waterCount++;
    this.state.lastWaterTimestamp = Date.now();
    this.saveToStorage();
    return {
      count: this.state.waterCount,
      goal: this.state.waterGoal,
      completedGoal: this.state.waterCount >= this.state.waterGoal
    };
  }

  logStretchCompleted() {
    this.state.stretchCount++;
    this.state.breaksCompleted++;
    this.state.lastStretchTimestamp = Date.now();
    this.saveToStorage();
    return {
      count: this.state.stretchCount,
      goal: this.state.stretchGoal
    };
  }

  logSnooze() {
    this.state.snoozeCount++;
    this.saveToStorage();
  }

  getReceptivityFactor() {
    const totalInterventions = this.state.waterCount + this.state.stretchCount + this.state.snoozeCount;
    if (totalInterventions === 0) return 0.85;
    const accepted = this.state.waterCount + this.state.stretchCount;
    return Math.max(0.2, Math.min(1.0, accepted / totalInterventions));
  }

  getStats() {
    return { ...this.state };
  }
}

export const wellnessService = new BrambleWellnessService();
export const brambleWellness = wellnessService;
