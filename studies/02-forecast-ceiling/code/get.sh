U=https://github.com/sportsdataverse/sportsdataverse-data/releases/download
for y in 2018 2019 2020 2021 2022 2023 2024 2025 2026 2027; do
for z in "team_$y espn_nba_team_boxscores/team_box_$y" "player_$y espn_nba_player_boxscores/player_box_$y" "pbp_$y espn_nba_pbp/play_by_play_$y"; do set -- $z
[ "$1" = pbp_2018 ] || [ -s raw/$1.parquet ] || curl -sSfL --retry 3 -o raw/$1.parquet $U/$2.parquet || echo FAIL $1; done; done
curl -sSfL --retry 3 -o raw/lines.parquet https://raw.githubusercontent.com/sportsdataverse/hoopR-nba-data/main/nba/betting_lines/closing_lines_odds_api.parquet || echo FAIL lines
