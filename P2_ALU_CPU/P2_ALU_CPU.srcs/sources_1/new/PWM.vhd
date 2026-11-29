----------------------------------------------------------------------------------
-- Company: 
-- Engineer: 
-- 
-- Create Date: 11/29/2026 12:44:05 AM
-- Design Name: PIC - Mejora 2a (LED tricolor)
-- Module Name: PWM - Behavioral
-- Project Name: LCSE - Practica 2 (PIC)
-- Target Devices: Nexys A7-100T (xc7a100tcsg324-1)
-- Tool Versions: Vivado 2026.1
-- Description:
--   Generador PWM de un canal para cada componente R, G, B de los LED
--   tricolor (LED16/LED17). No tiene contador propio: compara el diente de
--   sierra 'cnt' (bits bajos del contador del top, compartido por todos los
--   canales) con el ciclo de trabajo 'duty'.
--     pwm_out = '1' mientras cnt < duty
--   Con N = 8 y reloj de 20 MHz: f_PWM = 20 MHz / 256 ~ 78 kHz.
--   duty = 0 -> siempre apagado; duty = 2**N - 1 -> 255/256 (nunca 100 %).
--
-- Dependencies: ninguna. Se instancia en Nexys_PICtop (una vez por canal).
--
-- Revision:
-- Revision 0.01 - File Created
-- Revision 0.02 - Reset asincrono, como el resto del diseno: con el clk_wiz
--                 en reset no hay flancos de reloj, y un reset sincrono no
--                 llegaria a apagar el LED.
-- Additional Comments:
--   * Salida registrada (1 FF): evita glitches del comparador en el pin.
--     Latencia de 1 ciclo respecto a 'cnt'.
--   * 'duty' se usa al vuelo, sin capturarlo al inicio del periodo: si
--     cambia a mitad de periodo, ese periodo puede salir con un ciclo de
--     trabajo intermedio (o con dos pulsos). Inapreciable en un LED.
--   * Reset: asincrono, activo a nivel bajo.
-- Verificacion: tb_PWM (sim_1/new).
----------------------------------------------------------------------------------


library IEEE;
use IEEE.STD_LOGIC_1164.ALL;

-- Uncomment the following library declaration if using
-- arithmetic functions with Signed or Unsigned values
use IEEE.NUMERIC_STD.ALL;

-- Uncomment the following library declaration if instantiating
-- any Xilinx leaf cells in this code.
--library UNISIM;
--use UNISIM.VComponents.all;

entity PWM is
    generic ( N : positive := 8 );
    port ( Clk     : in  std_logic;
           Reset   : in  std_logic;
           cnt     : in  unsigned(N-1 downto 0);
           duty    : in  unsigned(N-1 downto 0);
           pwm_out : out std_logic );
end PWM;

architecture Behavioral of PWM is

begin

PWM_PROCESS: process(clk, Reset)
begin
  if Reset = '0' then
    pwm_out <= '0';
    
  elsif rising_edge(clk) then

    pwm_out <= '0';

    if cnt < duty then
      pwm_out <= '1';
    end if;

  end if;
end process;

end Behavioral;
