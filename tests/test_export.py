import pandas as pd

from export import export_ratings


def test_export_uses_local_catalog_and_writes_app_ratings(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    ratings_file = data_dir / "ratings.parquet"
    catalog_file = data_dir / "catalog_app.parquet"
    output_file = data_dir / "ratings.csv"

    pd.DataFrame(
        [
            {"user_id": user, "film_slug": slug, "rating": 4.5}
            for user in range(3)
            for slug in ("film-a", "film-b", "film-c")
        ]
        + [{"user_id": 0, "film_slug": "outside-catalog", "rating": 5.0}]
    ).to_parquet(ratings_file, index=False)
    pd.DataFrame({"film_slug": ["film-a", "film-b", "film-c"]}).to_parquet(
        catalog_file, index=False
    )

    exported = export_ratings(
        ratings_file,
        catalog_file,
        output_file,
        n_users=2,
        min_liked=3,
        hash_mod=1,
    )

    assert output_file.is_file()
    assert set(exported.columns) == {"user_id", "film_slug", "rating"}
    assert exported["user_id"].nunique() == 2
    assert set(exported["film_slug"]) == {"film-a", "film-b", "film-c"}
    assert len(pd.read_csv(output_file)) == 6
