from typing import Optional

import typer

from pricebot.core.pipeline import PipelineConfig, run_pipeline

app = typer.Typer(add_completion=False)


@app.command()
def health() -> None:
    typer.echo("ok")


@app.command()
def run(
    keyword: str = typer.Option(..., "--keyword"),
    platform: str = typer.Option(..., "--platform"),
    limit: int = typer.Option(200, "--limit"),
    out: str = typer.Option(..., "--out"),
    db: str = typer.Option("pricebot.db", "--db"),
    start_price: Optional[float] = typer.Option(None, "--start-price"),
    end_price: Optional[float] = typer.Option(None, "--end-price"),
    sort: Optional[str] = typer.Option(None, "--sort"),
    shop_type_filter: Optional[str] = typer.Option(None, "--shop-type-filter"),
    min_discount: Optional[float] = typer.Option(None, "--min-discount"),
    location_filter: Optional[str] = typer.Option(None, "--location-filter"),
) -> None:
    platforms = [p.strip() for p in platform.split(",") if p.strip()]
    if not platforms:
        raise typer.BadParameter("platform is required")
    products = run_pipeline(
        keyword,
        PipelineConfig(
            platforms=platforms,
            limit=limit,
            out_dir=out,
            db_path=db,
            start_price=start_price,
            end_price=end_price,
            sort=sort,
            shop_type_filter=shop_type_filter,
            min_discount=min_discount,
            location_filter=location_filter,
        ),
    )
    typer.echo(f"products={len(products)}")


def main() -> None:
    app()
