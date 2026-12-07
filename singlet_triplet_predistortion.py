
# ---------------------------------------------------
# SCRIPT BY QUINN
# BASED ON FUNCTION singlet_triplet_noramps BY XANDER
# ---------------------------------------------------
# SWEEPS DETUNING_LST BETWEEN 2 QUANTUM DOTS
# APPLY VARIABLE k = TO APPLY A PREDISTORTION TO THE PULSE
# PREDISTORTED SQUARE PULSE WILL SWEEP FROM V -> V(1+k)
# ---------------------------------------------------
# TO DO - NECESSARY 
# ---------------------------------------------------
# [ ] check to ensure that voltage does not exceed limit
# ---------------------------------------------------
# TO DO - FUTURE / LOW PRIORITY
# ---------------------------------------------------
# [ ] remove all those debugging prints
# [ ] compatibility with b2 (?)
# [ ] simulate functionality
# ---------------------------------------------------


# MAY NEED TO ADJUST CONFIGURATION
from configEx import *
from qm.qua import program
from qm import SimulationConfig
import copy
import numpy as np
from qualang_tools import voltage_gates
from qualang_tools.loops import from_array
from qualang_tools.results import fetching_tool


# ---------------------------------------------------
# CALL WITH
# ---------------------------------------------------
# * MAY NEED TO ADJUST _new functions to ensure they work!
# * CALL BELOW EXPECTS k TO BE STORED IN VARIABLE k

'''dc_signal = singlet_triplet_predistortion(qmm, sweep_gateX, \
                  V_control_new, int(control_time_ns), int(ramp_control_ns), \
                  detuning_lst_new, durations_detuning, int(detuning_ramp), \
                  V_control3_new, int(control2_time_ns), int(detuning_ramp), \
                  V_meas_new, int(meas_time_ns), int(ramp_meas_ns), \
                      max_amp, n_avg_freq_scan, int(wait_time_ns), meas_wait, \
                          B2_empty_time_ns, ramp_B2_empty_ns, B2_empty, max_amp_b2, \
                        detuning1_new, detuning3_new, int(time_detuning1), int(time_detuning3), int(detuning_ramp1), int(detuning_ramp3), k=k,ramp_down_time_ns=ramp_control_ns, final_ramp_time_ns=ramp_control_ns)
'''





# based on singlet_triplet_noramps
# 
def singlet_triplet_predistortion(qmm, sweep_gate2,V_control, control_time_ns, ramp_control_ns,detuning_lst, durations, detuning_ramp,V_control2, control2_time_ns, ramp_control2_ns_lst,V_meas, meas_time_ns, ramp_meas_ns,max_amp, n_avg, int_wait_time_ns, meas_wait,B2_empty_time_ns, ramp_B2_empty_ns, B2_empty, max_amp_b2,detuning1, detuning3, time_detuning1, time_detuning3, detuning_ramp1, detuning_ramp3,
                                k=0, ramp_down_time_ns=0, final_ramp_time_ns=0,simulate=False):       
    ## Makes a two 2D map using a voltage-list. Much faster than sending commands to qdac
    local_config = copy.deepcopy(config)
    seq = voltage_gates.VoltageGateSequence(local_config, ["P2_sticky"])
    # seq_b2 = VoltageGateSequence(local_config, ["B2_sticky"])
    '''print(n_avg)
    print(V_control)
    print(detuning1, detuning3)
    print(time_detuning1, time_detuning3, control_time_ns, control2_time_ns)
    print(f"control_time_ns {control_time_ns}")
    print(f"ramp_control_ns {ramp_control_ns}")
    print(f"max amplitude, {max_amp}")
    print(f"durations : {durations}")
    print(f"measure time, measure wait : {meas_time_ns} , {meas_wait}")
    print(f"V_meas : {V_meas}")
    print(f"V_control : {V_control}")
    print(f"V_control2 : {V_control2}")'''
    
    with program() as init_control_meas:
        n = declare(int)  # QUA integer used as an index for the averaging loop
        # k = declare(int)
        ramp = declare(int)
        t = declare(int)
        detuning2 = declare(fixed)
        
        
        with for_(n, 0, n < n_avg, n + 1):  # The averaging loop
            # with for_(*from_array(ramp, ramp_control2_ns_lst)):
              
            with for_(*from_array(detuning2, detuning_lst)):
                with for_(*from_array(t, durations)):
                    wait(int_wait_time_ns*u.ns,'P2_sticky') # initialise at 0
                    wait(int_wait_time_ns*u.ns,'TIA')
                    
                    
                    
                    # control
                    seq.add_step(duration=control_time_ns, level=[V_control], ramp_duration=ramp_control_ns)
                    wait((ramp_control_ns+control_time_ns)*u.ns,'TIA')

                    #happens after compensation pulse thingy
                    
                    # control 2
                    seq.add_step(duration=time_detuning1, level=[detuning1])
                    wait((4+time_detuning1) >> 2,'TIA')
                    #seq.add_step(duration=t, level=[detuning2*(1)]) 
                    #wait((16+t) >> 2,'TIA')
                    

                    #seq.add_step(duration=16, level=[detuning2*(1)]) 
                    #wait((16) >> 2,'TIA')
                    
                    seq.add_step(duration=16, level=[detuning2*(1)]) 
                    wait((16+4) >> 2,'TIA')
                    
                    seq.add_step(duration=16, level=[detuning2*(1+k)], ramp_duration=t) 
                    wait((5000+t+16) >> 2,'TIA')


                    #seq.add_step(duration=16, ramp_duration=t*4, level=[detuning2 * ( 1+k)]) # 16 or 16 + k D:
                    #wait((4+t+16) >> 2,'TIA')


                    
                    seq.add_step(duration=time_detuning3, level=[detuning3])
                    wait((4+time_detuning3) >> 2,'TIA')
                    
                    seq.add_step(duration=control2_time_ns, level=[V_control2])
                    wait((4+control2_time_ns)*u.ns,'TIA')
                    # meas
                    seq.add_step(duration=meas_time_ns+meas_wait, level=[V_meas], ramp_duration=ramp_meas_ns)
                    wait((ramp_meas_ns+meas_wait)*u.ns,'TIA')
                    dc_signal, dc_signal_st = DC_current_sensing_macro()
                    # compensation

                    ######
                    ## RESET AT END OF PULSE SEQUENCE TO 0
                    ######
                    seq.add_compensation_pulse(max_amplitude = max_amp) # creates a dip that is usually suquare # applied in the space where the ramp to zero ramp wold be
                    # becomes a large long bump if there is measure time
                    seq.ramp_to_zero(duration=400 >> 2) # slopes up to 0 point if no compensation
                    align()
                
     
        # Stream processing section used to process the data before saving it.
        with stream_processing():
            # n_st.save("iteration")
            dc_signal_st.buffer(len(durations)).buffer(len(detuning_lst)).buffer(n_avg).save("dc_signal")



    if simulate:

        sim_config = SimulationConfig(duration=1000)
        job = qmm.simulate(local_config, init_control_meas, sim_config)
        samples = job.get_simulated_samples()
        return samples
    else:
        qm = qmm.open_qm(local_config)
        qm.clear_queue()

        job = qm.execute(init_control_meas)
        # Get results from QUA program and initialize live plotting
        results = fetching_tool(job, data_list=["dc_signal"], mode="live")
        # Live plotting
        #fig = plt.figure()
        #interrupt_on_close(fig, job)  # Interrupts the job when closing the figure
        while results.is_processing():
            # Fetch the data from the last OPX run corresponding to the current slow axis iteration
            DC_signal = results.fetch_all()
        return DC_signal





