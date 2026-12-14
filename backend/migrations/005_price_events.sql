-- P9.7: price changes are tape events too
ALTER TABLE events DROP CONSTRAINT events_type_check;
ALTER TABLE events ADD CONSTRAINT events_type_check CHECK (type IN ('release','trend','listing','mention','paper','price'));
