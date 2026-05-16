export type Decision = "go" | "punt" | "fg";

export interface CoachRow {
  coach: string;
  slug: string;
  team?: string;
  plays: number;
  total_wp_loss: number;
  mean_wp_loss: number;
  total_ci_lo: number;
  total_ci_hi: number;
  mean_ci_lo: number;
  mean_ci_hi: number;
  agreement_rate: number;
  n_go: number;
  n_punt: number;
  n_fg: number;
  rec_go: number;
  rec_punt: number;
  rec_fg: number;
}

export interface PlayRow {
  play_id: number;
  game_id: string;
  season: number;
  week: number;
  posteam: string;
  defteam: string;
  qtr: number;
  ydstogo: number;
  yardline_100: number;
  game_seconds_remaining: number;
  half_seconds_remaining: number;
  score_differential: number;
  posteam_score: number;
  defteam_score: number;
  posteam_timeouts_remaining: number;
  defteam_timeouts_remaining: number;
  goal_to_go: number;
  actual_decision: Decision;
  recommendation: Decision;
  e_wp_go: number;
  e_wp_punt: number;
  e_wp_fg: number;
  p_convert: number;
  p_make_fg: number;
  expected_net_punt: number;
  best_wp: number;
  actual_wp: number;
  wp_loss: number;
  agreed: number;
  red_zone: number;
  two_minute_drill: number;
  own_territory: number;
  fg_range: number;
  field_goal_result: string | null;
  fourth_down_converted: number | null;
  fourth_down_failed: number | null;
  yards_gained: number | null;
  desc: string;
}

export interface CoachDetail {
  summary: {
    coach: string;
    plays: number;
    total_wp_loss: number;
    mean_wp_loss: number;
    agreement_rate: number;
  };
  plays: PlayRow[];
}

export interface WpCurvePoint {
  play_id: number;
  qtr: number;
  game_seconds_remaining: number;
  down: number | null;
  ydstogo: number | null;
  yardline_100: number;
  posteam: string;
  score_differential: number;
  posteam_score: number;
  defteam_score: number;
  wp: number;
  desc: string;
  play_type: string | null;
}

export interface WpCurve {
  focal_play_id: number;
  focal_offense: string;
  plays: (WpCurvePoint & { wp_focal: number; is_focal: boolean })[];
}

export interface Meta {
  seasons: number[];
  plays_scored: number;
  coaches: number;
  model_metrics: {
    wp: {
      log_loss: number;
      brier: number;
      auc: number;
      nflfastR_log_loss?: number;
      nflfastR_brier?: number;
      test_plays: number;
    };
    conversion: {
      test_log_loss: number;
      test_brier: number;
      overall_convert_rate: number;
    };
    fg: {
      test_log_loss: number;
      test_brier: number;
      overall_make_rate: number;
    };
    punt: {
      punts: number;
      overall_net_yards: number;
      p_blocked: number;
    };
  };
}
