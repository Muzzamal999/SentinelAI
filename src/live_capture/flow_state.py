"""Per-flow packet bookkeeping for live capture (Phase 8). A "flow" is a
bidirectional 5-tuple (src ip/port, dst ip/port, protocol) — the same
definition CICFlowMeter uses, since that's what the model was trained
against (see docs/system_specification.md section 7 and
docs/phase_8_report.md for the full design/caveats).

No packet payload is ever read or stored here — only lengths, timestamps,
TCP flags, and window sizes."""

from dataclasses import dataclass, field

Protocol = int  # 6 = TCP, 17 = UDP
FlowKey = tuple[str, int, str, int, Protocol]


def canonical_key(src_ip: str, src_port: int, dst_ip: str, dst_port: int, protocol: Protocol) -> FlowKey:
    """Same key regardless of which side sent this particular packet, so a
    reply routes to the flow its request created."""
    if (src_ip, src_port) <= (dst_ip, dst_port):
        return (src_ip, src_port, dst_ip, dst_port, protocol)
    return (dst_ip, dst_port, src_ip, src_port, protocol)


@dataclass
class TcpFlags:
    fin: bool = False
    syn: bool = False
    rst: bool = False
    psh: bool = False
    ack: bool = False
    urg: bool = False


@dataclass
class Flow:
    """Accumulates packet-level stats for one flow. `forward` is defined by
    whichever side sent the first packet — every later packet is forward
    or backward relative to that."""

    forward_src_ip: str
    forward_src_port: int
    destination_port: int
    protocol: Protocol
    activity_timeout_seconds: float

    start_time: float = 0.0
    last_time: float = 0.0

    fwd_lengths: list[int] = field(default_factory=list)
    bwd_lengths: list[int] = field(default_factory=list)
    fwd_timestamps: list[float] = field(default_factory=list)
    bwd_timestamps: list[float] = field(default_factory=list)
    all_timestamps: list[float] = field(default_factory=list)

    fwd_header_bytes: list[int] = field(default_factory=list)
    bwd_header_bytes: list[int] = field(default_factory=list)
    fwd_payload_packets: int = 0

    fin_count: int = 0
    rst_count: int = 0
    psh_count: int = 0
    ack_count: int = 0
    urg_count: int = 0
    fwd_psh_count: int = 0
    fwd_urg_count: int = 0

    init_win_fwd: int = -1
    init_win_bwd: int = -1
    _init_win_fwd_set: bool = False
    _init_win_bwd_set: bool = False

    active_durations: list[float] = field(default_factory=list)
    idle_durations: list[float] = field(default_factory=list)
    _burst_start: float = 0.0
    _burst_last: float = 0.0
    _started: bool = False

    def is_forward(self, src_ip: str, src_port: int) -> bool:
        return (src_ip, src_port) == (self.forward_src_ip, self.forward_src_port)

    def add_packet(
        self,
        timestamp: float,
        is_forward: bool,
        total_length: int,
        header_length: int,
        payload_length: int,
        window: int | None,
        flags: TcpFlags | None,
    ) -> None:
        if not self._started:
            self.start_time = timestamp
            self._burst_start = timestamp
            self._started = True
        else:
            gap = timestamp - self.last_time
            if gap > self.activity_timeout_seconds:
                self.active_durations.append(self._burst_last - self._burst_start)
                self.idle_durations.append(gap)
                self._burst_start = timestamp

        self.last_time = timestamp
        self._burst_last = timestamp
        self.all_timestamps.append(timestamp)

        if is_forward:
            self.fwd_lengths.append(total_length)
            self.fwd_timestamps.append(timestamp)
            self.fwd_header_bytes.append(header_length)
            if payload_length > 0:
                self.fwd_payload_packets += 1
            if window is not None and not self._init_win_fwd_set:
                self.init_win_fwd = window
                self._init_win_fwd_set = True
        else:
            self.bwd_lengths.append(total_length)
            self.bwd_timestamps.append(timestamp)
            self.bwd_header_bytes.append(header_length)
            if window is not None and not self._init_win_bwd_set:
                self.init_win_bwd = window
                self._init_win_bwd_set = True

        if flags is not None:
            self.fin_count += int(flags.fin)
            self.rst_count += int(flags.rst)
            self.psh_count += int(flags.psh)
            self.ack_count += int(flags.ack)
            self.urg_count += int(flags.urg)
            if is_forward:
                self.fwd_psh_count += int(flags.psh)
                self.fwd_urg_count += int(flags.urg)

    def close_final_burst(self) -> None:
        """Call once, when the flow is finalized — the last active burst
        never got closed by a gap, since nothing arrived after it."""
        if self._started:
            self.active_durations.append(self._burst_last - self._burst_start)

    def is_finished_by_flags(self) -> bool:
        return self.fin_count > 0 or self.rst_count > 0
