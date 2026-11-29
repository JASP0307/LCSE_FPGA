-------------------------------------------------------------------------------
-- tb_PWM.vhd
-- Banco de pruebas autocomprobado del generador PWM (mejora 2a, LED tricolor).
--
-- Interfaz que se supone (la del plan; si cambia, basta con tocar el
-- componente y la instancia):
--   generic N       : ancho del contador y del ciclo de trabajo (8)
--   Clk, Reset      : reloj y reset asincrono activo a nivel bajo
--   cnt             : unsigned(N-1 downto 0), diente de sierra (bits bajos
--                     del contador del top)
--   duty            : unsigned(N-1 downto 0), ciclo de trabajo
--   pwm_out         : '1' durante 'duty' ciclos de cada periodo de 2**N
--
-- La TB genera su propio contador, igual que el del top (se pone a 0 con el
-- reset y avanza en cada flanco de subida). Los estimulos cambian en el
-- flanco de BAJADA y pwm_out se muestrea tambien en el de bajada.
--
-- Que se comprueba en cada medida (un periodo completo, con duty estable):
--   * ciclos a '1' = duty exactamente;
--   * un unico pulso por periodo (nada de pulsos partidos);
--   * el pulso empieza al principio del periodo: con salida registrada se
--     ve cuando cnt = 1 (latencia 1), con salida combinacional cuando cnt = 0
--     (latencia 0). Se aceptan las dos, pero se informa de cual es y debe ser
--     la misma en todas las medidas.
-- Casos: duty 0, 1, 64, 128, 200, 254, 255; cambio de duty a mitad de
-- periodo (el periodo mixto solo se informa: depende de si el diseno
-- captura duty al empezar el periodo); reset asincrono con la salida a '1'.
--
-- Uso: top de simulacion tb_PWM, "run all". Mensaje final:
--   *** TEST PWM SUPERADO ***   o   *** TEST PWM CON ERRORES ***
-------------------------------------------------------------------------------
library IEEE;
use IEEE.std_logic_1164.all;
use IEEE.numeric_std.all;

entity tb_PWM is
end tb_PWM;

architecture TestBench of tb_PWM is

  component PWM
    generic ( N : positive := 8 );
    port ( Clk     : in  std_logic;
           Reset   : in  std_logic;
           cnt     : in  unsigned(N-1 downto 0);
           duty    : in  unsigned(N-1 downto 0);
           pwm_out : out std_logic );
  end component;

  constant N      : positive := 8;
  constant PERIOD : positive := 2**N;                      -- ciclos por periodo PWM
  constant T_CLK  : time     := 50 ns;                     -- 20 MHz

  signal Clk     : std_logic := '0';
  signal Reset   : std_logic := '0';
  signal cnt     : unsigned(N-1 downto 0) := (others => '0');
  signal duty    : unsigned(N-1 downto 0) := (others => '0');
  signal pwm_out : std_logic;

  signal fin     : boolean := false;

begin

  UUT : PWM
    generic map ( N => N )
    port map (
      Clk     => Clk,
      Reset   => Reset,
      cnt     => cnt,
      duty    => duty,
      pwm_out => pwm_out );

  Clk <= not Clk after T_CLK/2 when not fin else '0';

  -- Contador de la TB, igual que el del top (sin el recorte en 100 M)
  p_cnt : process (Reset, Clk)
  begin
    if Reset = '0' then
      cnt <= (others => '0');
    elsif rising_edge(Clk) then
      cnt <= cnt + 1;
    end if;
  end process;

  p_stim : process

    variable errs    : natural := 0;
    variable latency : integer := -1;    -- -1 = aun no medida

    procedure check (cond : boolean; msg : string) is
    begin
      if not cond then
        errs := errs + 1;
        report msg severity error;
      end if;
    end procedure;

    -- Espera hasta el flanco de bajada en que cnt vale 'v'
    procedure wait_cnt (v : natural) is
    begin
      loop
        wait until falling_edge(Clk);
        exit when cnt = to_unsigned(v, N);
      end loop;
    end procedure;

    -- Cuenta los '1' y los flancos de subida de pwm_out en un periodo completo
    -- que empieza en el flanco de bajada actual (incluido). El recuento de
    -- flancos es circular: compara la ultima muestra con la primera.
    -- Si change_at >= 0, a mitad de la ventana (al llegar cnt a change_at) se
    -- cambia duty a new_duty: sirve para medir el periodo "mixto".
    procedure sample_period (variable highs, rises, rise_at : out integer;
                             constant change_at : in integer := -1;
                             constant new_duty  : in natural := 0) is
      variable first, prev : std_logic;
      variable h, r, at    : integer;
    begin
      h := 0; r := 0; at := -1;
      first := pwm_out;
      prev  := pwm_out;
      if pwm_out = '1' then h := 1; end if;
      for i in 1 to PERIOD-1 loop
        wait until falling_edge(Clk);
        if change_at >= 0 and cnt = to_unsigned(change_at, N) then
          duty <= to_unsigned(new_duty, N);
        end if;
        if pwm_out = '1' then h := h + 1; end if;
        if prev = '0' and pwm_out = '1' then
          r := r + 1; at := to_integer(cnt);
        end if;
        check(pwm_out = '0' or pwm_out = '1',
              "pwm_out con valor no logico (" & std_logic'image(pwm_out) & ")");
        prev := pwm_out;
      end loop;
      if prev = '0' and first = '1' then         -- el pulso cruza el inicio de la ventana
        r := r + 1; at := (to_integer(cnt) + 1) mod PERIOD;
      end if;
      highs := h; rises := r; rise_at := at;
    end procedure;

    -- Fija duty, deja pasar un periodo entero para que se asiente y mide el
    -- siguiente
    procedure measure (d : natural) is
      variable highs, rises, rise_at : integer;
    begin
      wait until falling_edge(Clk);
      duty <= to_unsigned(d, N);
      wait_cnt(PERIOD/2);                        -- sobra al menos medio periodo
      wait_cnt(PERIOD/2);                        -- y otro entero completo
      sample_period(highs, rises, rise_at);

      report "  duty=" & integer'image(d) & ": " & integer'image(highs) &
             " ciclos a '1', " & integer'image(rises) & " pulso(s)" &
             ", empieza en cnt=" & integer'image(rise_at);

      check(highs = d, "duty=" & integer'image(d) & ": " & integer'image(highs) &
                       " ciclos a '1' por periodo (se esperaban " & integer'image(d) & ")");
      if d = 0 then
        check(rises = 0, "duty=0: la salida no debe encenderse nunca");
      else
        check(rises = 1, "duty=" & integer'image(d) & ": " & integer'image(rises) &
                         " pulsos por periodo (se esperaba 1)");
        if rises = 1 then
          check(rise_at = 0 or rise_at = 1,
                "duty=" & integer'image(d) & ": el pulso empieza en cnt=" &
                integer'image(rise_at) & " (se esperaba al principio del periodo)");
          if latency = -1 then
            latency := rise_at;
          else
            check(rise_at = latency, "duty=" & integer'image(d) &
                  ": latencia distinta de la de medidas anteriores");
          end if;
        end if;
      end if;
    end procedure;

    variable highs, rises, rise_at : integer;

  begin
    -------------------------------------------------------------------------
    report "CASO 0: salida a '0' durante el reset";
    duty  <= to_unsigned(128, N);
    Reset <= '0';
    for i in 1 to 10 loop
      wait until falling_edge(Clk);
      check(pwm_out = '0', "pwm_out /= '0' con Reset activo");
    end loop;
    wait until falling_edge(Clk);
    Reset <= '1';

    -------------------------------------------------------------------------
    report "CASO 1: ciclos de trabajo estables";
    measure(0);
    measure(1);
    measure(64);
    measure(128);
    measure(200);
    measure(254);
    measure(255);                    -- maximo: 255/256, nunca 100 %
    measure(0);                      -- de nuevo a 0 desde el maximo
    if latency = 0 then
      report "  Latencia 0: salida combinacional (cnt < duty sin registrar)";
    elsif latency = 1 then
      report "  Latencia 1: salida registrada";
    end if;

    -------------------------------------------------------------------------
    report "CASO 2: cambio de duty a mitad de periodo (64 -> 192)";
    measure(64);
    wait_cnt(1);                                 -- periodo mixto: solo se informa
    sample_period(highs, rises, rise_at, 100, 192);
    report "  Periodo mixto: " & integer'image(highs) & " ciclos a '1' en " &
           integer'image(rises) & " pulso(s). 64 en 1 pulso = duty capturado al " &
           "inicio del periodo; mas ciclos o 2 pulsos = duty usado al vuelo";
    sample_period(highs, rises, rise_at);        -- el siguiente ya debe ser 192
    check(highs = 192, "tras el cambio: " & integer'image(highs) &
                       " ciclos a '1' (se esperaban 192)");
    check(rises = 1, "tras el cambio: " & integer'image(rises) & " pulsos (se esperaba 1)");

    -------------------------------------------------------------------------
    report "CASO 3: reset asincrono con la salida a '1'";
    measure(200);
    wait_cnt(50);                                -- dentro del pulso
    check(pwm_out = '1', "antes del reset la salida deberia estar a '1'");
    wait for T_CLK/4;                            -- lejos de cualquier flanco
    Reset <= '0';
    wait for 1 ns;
    check(pwm_out = '0', "el reset no pone pwm_out a '0' de forma asincrona");
    for i in 1 to 5 loop
      wait until falling_edge(Clk);
      check(pwm_out = '0', "pwm_out /= '0' con Reset activo");
    end loop;
    Reset <= '1';
    measure(200);                                -- vuelve a funcionar

    -------------------------------------------------------------------------
    report "FIN: errores=" & integer'image(errs);
    if errs = 0 then
      report "*** TEST PWM SUPERADO ***";
    else
      report "*** TEST PWM CON ERRORES ***" severity error;
    end if;
    fin <= true;
    wait;
  end process;

end TestBench;
