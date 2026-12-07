from datetime import datetime, timedelta, timezone

import psycopg
from psycopg.rows import dict_row


def read_crm_batches(
    conn,
    cutoff,
    previous_watermark=None,
    batch_size=100_000
):
    if type(batch_size) is not int or batch_size < 1:
        raise ValueError("Invalid batch size")

    if cutoff.utcoffset() != timedelta(0):
        raise ValueError("Cutoff must be UTC")

    lower_bound = None

    if previous_watermark is not None:
        previous_time, _ = previous_watermark

        if (
            previous_time.utcoffset() != timedelta(0)
            or previous_time > cutoff
        ):
            raise ValueError("Invalid previous watermark")

        lower_bound = previous_time - timedelta(hours=24)

    cursor = None

    with conn.transaction():
        conn.execute(
            "SET TRANSACTION ISOLATION LEVEL "
            "REPEATABLE READ READ ONLY"
        )

        with conn.cursor(row_factory=dict_row) as db:

            while True:
                query = """
                    SELECT
                        crm_customer_id,
                        web_user_id,
                        customer_name,
                        email,
                        city,
                        loyalty_id,
                        loyalty_tier,
                        created_at,
                        updated_at
                    FROM crm.customers
                    WHERE updated_at <= %s
                """

                params = [cutoff]

                if lower_bound is not None:
                    query += " AND updated_at >= %s"
                    params.append(lower_bound)

                if cursor is not None:
                    query += """
                        AND (updated_at, crm_customer_id)
                        > (%s, %s)
                    """
                    params.extend(cursor)

                query += """
                    ORDER BY updated_at, crm_customer_id
                    LIMIT %s
                """

                params.append(batch_size)

                db.execute(query, params)
                rows = db.fetchall()

                if not rows:
                    break

                last = rows[-1]

                cursor = (
                    last["updated_at"],
                    last["crm_customer_id"]
                )

                yield rows


if __name__ == "__main__":
    import getpass

    cutoff = datetime(
        2019, 9, 1, tzinfo=timezone.utc
    )

    total = 0
    batches = 0
    watermark = None

    with psycopg.connect(
        host="crm-postgres",
        port=5432,
        dbname="customer360_crm",
        user="crm_reader",
        password=getpass.getpass("CRM password: "),
        connect_timeout=10,
        autocommit=True
    ) as conn:

        for batch in read_crm_batches(
            conn, cutoff, batch_size=30_000
        ):
            batches += 1
            total += len(batch)

            last = batch[-1]

            watermark = (
                last["updated_at"],
                last["crm_customer_id"]
            )

            print(f"Batch {batches}: {len(batch):,} records")

    print(f"Total records: {total:,}")
    print(f"Total batches: {batches}")
    print(f"Last watermark: {watermark}")